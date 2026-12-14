# ADR-0004: Pilot in an 8x2 Tiny Tapeout configuration with latch storage

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, cad-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-AREA-002, REQ-MEM-006, REQ-IF-006, RISK-008, ADR-0001

## Context

The state's tile setting is `estimate`, so S3 sizes the pilot and suggests the tile configuration. The pilot holds about 16,400 NAND2 equivalents of logic and about 3,328 bits of storage [A1]. Tiny Tapeout fits about 320 flip-flops or up to 512 latch bits per tile [S1]; a tile is about 167 x 108 µm and the largest configuration is 8x2 [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 8x2, storage in latches (3,072 bits) plus 256 flip-flops | Fits with about 13% headroom after a 15% margin | Uses the largest configuration; latch timing needs care | [S1][S2][A1] |
| B | 8x2, all storage in flip-flops | Simplest timing | About 3,328 flip-flops need about 10 tiles on their own and do not fit with the logic | [S1][A1] |
| C | 6x2, latch storage, four MACs instead of eight | Smaller, cheaper | Halves the MAC slice the pilot is meant to prove; little cost saving (tiles are a tiny part of the pilot NRE) | [A1] |

## Decision

We choose option A: one 8x2 slot on TTSKY27a, latch storage for activations and the KV cache, flip-flops for scratch, eight W4A8 MACs. The tile price barely moves the pilot cost, so the larger slot buys margin, not cost.

## Consequences

- Positive: the full engine slice is proven; the area tree closes with headroom.
- Negative and accepted trade-offs: no larger configuration exists if RTL grows; the fallback is option C or the chipIgnite die (ADR-0001).
- Follow-ups: REQ-AREA-002, REQ-MEM-006; RISK-008 tracks the fit.
- How to revisit: a post-synthesis area above the 245,290 µm² available after the margin.

## Assumptions

- [A1] From `docs/product-research/requirements/ppa-budget.md` version 0.1: area leaves of 27,527, 56,303, 18,768, 95,232 and 14,438 µm² against a 288,576 µm² outline with a 15% margin.

## Sources

- [S1] Tiny Tapeout memory specification, read 2026-12-14: about 320 DFFs per tile; up to 512 latch bits in one tile. https://tinytapeout.com/specs/memory/
- [S2] Tiny Tapeout ttsky-verilog-template info.yaml, read 2026-12-14: tile about 167 x 108 µm; 1x1 to 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
