# ADR-0004: Integration interface of the CN-4K IP

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-IF-001 to REQ-IF-006, REQ-MEM-003, MR-010, COMP-arm-ethos-u85, COMP-cadence-neo-npu, COMP-quadric-chimera-qc-perform

## Context

CN-4K is licensed into SoCs whose fabric, memory controller and host CPU belong to the licensee (MR-010). Its interface decides how fast a licensee integrates it and whether it can stream weights for small LLMs: WL-01 needs about 22.8 GB/s of weight reads [S1]. Licensable NPUs use standard AMBA buses: Arm Ethos-U85 up to six 128-bit AXI5 interfaces [S2], Cadence Neo 128-, 256- or 512-bit AXI [S3], Quadric AXI up to 1,024 bits per cycle [S4]. The pilot is a different case: it has only the 24 Tiny Tapeout pins [S5].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Two 256-bit AXI4 manager ports (64 GB/s at 1.0 GHz), 32-bit AXI4-Lite control, APB4 debug, interrupts and a power handshake; pilot on SPI plus 8-bit streams | Every client SoC fabric accepts AXI4; 64 GB/s covers WL-01 and WL-05 with headroom; matches licensable NPU practice | Not coherent; licensees wanting CHI must bridge | [S1][S2][S3][S6] |
| B | One 512-bit AXI4 port | Same bandwidth, one port | One port cannot separate weight and activation traffic; wide single ports congest some fabrics | [S3] |
| C | AMBA CHI coherent port | Coherent access to CPU caches | More verification; few client NPUs need coherence for inference | Team judgement [A1] |
| D (do nothing) | Leave to S4 | — | Interfaces and bandwidth rows cannot be written | — |

## Decision

We choose option A, because AXI4 is what client SoC fabrics and competing licensable NPUs use, and two 256-bit ports give the 64 GB/s the PPA budget needs with separate weight and activation streams; the pilot uses SPI and 8-bit streams because the Tiny Tapeout pins allow nothing wider.

## Consequences

- Positive: integration by standard AXI; bandwidth share for weight streaming of 40 GB/s [S6].
- Negative and accepted trade-offs: no coherent port in the MVP; pilot throughput bound by its 8-bit stream.
- Follow-ups: `interfaces.md` rows; SPEC interface rows; S4 sizes the AXI outstanding-transaction depth.
- How to revisit: a licensee requires CHI or AXI5, or the S4 model shows 64 GB/s is not enough for WL-05.

## Assumptions

- [A1] Inference jobs move whole tensors by DMA, so cache coherence with the CPU is not needed for the catalogue workloads.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 needs about 22.8 GB/s of weight reads.
- [S2] Arm Newsroom, "Arm Ethos-U85", 2024-04-09, retrieved 2026-12-14: up to six 128-bit AXI5 interfaces. https://newsroom.arm.com/blog/ethos-u85
- [S3] Cadence, Neo NPU product page, 2024-03-06, retrieved 2026-12-14: AXI interface widths of 128, 256 or 512 bits. https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html
- [S4] Edge AI and Vision Alliance (Quadric press release), 2024-07-16, retrieved 2026-12-14: AXI interfaces up to 1,024 bits per cycle. https://www.edge-ai-vision.com/2024/07/quadrics-3rd-generation-chimera-gpnpu-product-family-expands-to-864-tops-adds-automotive-grade-safety-enhanced-versions/
- [S5] Tiny Tapeout, FAQ, retrieved 2026-12-14: 24 general-purpose IO pins. https://tinytapeout.com/faq/
- [S6] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: 64 GB/s DRAM bandwidth root; 40 GB/s weight streaming.
