---
name: noc-and-interconnect
description: Use when S4 must decide how blocks talk to each other and to the outside - on-chip interconnect or NoC, DMA engines, host port, memory controller ports, bus widths and masters - and write those blocks and their interfaces into docs/architecture-and-plan/architecture/architecture-spec.md; or when someone asks whether the interconnect can carry the DRAM bandwidth, which bus protocol to use, or where DMA sits.
when_to_use: Trigger phrases include "interconnect", "NoC", "network on chip", "AXI", "DMA", "host interface", "bus width", "memory port".
paths:
  - docs/architecture-and-plan/architecture/architecture-spec.md
---

# On-chip interconnect, DMA and host ports (S4)

## Purpose

Design the paths that move data: the on-chip interconnect (a crossbar, a bus fabric or a network on chip), the DMA engines that move tiles between DRAM and SRAM, the host port and the memory-controller port. Each becomes a block of the architecture spec, with its interfaces and the requirements it carries, sized so the selected design point's DRAM bandwidth and the host's needs actually reach the compute. Owner: `chief-architect` (contract §8).

**Other SoCs:** for a microcontroller, the same rows describe the bus matrix (AHB or AXI), the DMA, the peripheral bridge and the debug port.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `profile`, `pdk`.
- Frozen, read only: `docs/product-research/requirements/interfaces.md` (host, memory and debug interfaces with their `REQ-IF-` IDs), `docs/product-research/requirements/srs.md`, `docs/product-research/requirements/ppa-budget.md` (DRAM bandwidth tree).
- `docs/architecture-and-plan/architecture/design-space.md` (the selected point's DRAM bandwidth and clock) and `roofline.md`.
- `docs/architecture-and-plan/architecture/sota-survey.md`: `interconnect` techniques and how the references attach to their hosts.

## Outputs

Rows of the Block table in `docs/architecture-and-plan/architecture/architecture-spec.md` (contract §4.1) for the interconnect-related blocks, exact header:

```text
| ID | Block | Function | Interfaces | Req |
```

Typically `BLK-dma` (descriptor fetch and DRAM-SRAM transfers), `BLK-ddr-ctrl` (memory controller and PHY), `BLK-host-if` (host link) and, when it is a block of its own, `BLK-noc`; the `Interfaces` cell names the protocol and the masters and slaves. An `## Interconnect and interfaces` section in the same document states widths, clocks and the bandwidth arithmetic.

## Procedure

1. **Read the state and the interface requirements.** Run `npu-state show --json`. List every `REQ-IF-` row (protocol, lanes, rate) and the DRAM bandwidth of the selected design point.
2. **Size the memory path first.** The path from the memory controller to the SRAM must carry the design point's DRAM bandwidth: width (bytes) × clock (GHz) ≥ bandwidth (GB/s), with headroom for arbitration. Show the arithmetic in the document with tags or the run ID.
3. **Choose the topology.** A shared bus or crossbar is enough for a few masters (DMA, host port, control core); a NoC pays off when many compute tiles share memory. Take the choice from the survey's references and say which one you follow.
4. **Place the DMA.** Descriptor-driven DMA lets compute overlap with transfers; decompression of compressed weights belongs in the DMA path so the array sees plain operands.
5. **Size the host port for its job.** The host link loads the model and the descriptors and returns results; it does not need the DRAM bandwidth unless the host streams weights. State the load time of the model at the link rate.
6. **Write the blocks.** Add or update the rows in the Block table with their interfaces and `Req` IDs (every `Must` `REQ-IF-` must appear), and the interconnect section with the arithmetic.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/architecture/architecture-spec.md
npu-trace evidence docs/architecture-and-plan/architecture/architecture-spec.md
npu-gate check G3
```

- `allocation_complete` needs every `Must` `REQ-IF-` cited in a Block (or Memory) row.
- `arch_spec_valid` checks that every `BLK-` cited anywhere in stage 2 is defined in the Block table.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; run-derived numbers cite their `RUN-` ID. Cite another document by its document ID or a row ID, not by version.
- **An interconnect narrower than the DRAM.** The roofline's memory roof assumes the full bandwidth reaches the SRAM; a narrow fabric lowers it silently.
- **The host as the data path.** Streaming weights through the host link turns a memory-bound decode into a link-bound one.
- **Protocol without masters.** Name who initiates each transfer; S5 turns this into ports and the CDC table.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (Block table), §6 (`arch_spec_valid`, `allocation_complete`).
- Arm, AMBA AXI protocol specification: https://developer.arm.com/documentation/ihi0022/latest
- W. J. Dally and B. Towles, "Route packets, not wires: on-chip interconnection networks", DAC 2001: https://doi.org/10.1145/378239.379048
- NVDLA hardware architecture (DBBIF and SRAMIF memory interfaces): https://nvdla.org/hw/v1/hwarch.html
