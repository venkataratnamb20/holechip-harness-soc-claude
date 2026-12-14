# ADR-0001: Pilot form (FPGA) and production node (partner's modern node)

- Status: Accepted
- Date: 2026-12-14
- Deciders: product-manager, program-manager, chief-architect; accepted by eval-runner (as user) at G1 on 2026-12-14
- Stage: S1
- Related: WL-17, RISK-007, RISK-008, IDEA-01, IDEA-02

## Context

Wren is soft IP released under an open licence, and the brief says first production silicon comes through a partner at a modern node [S1]. The project state records `pilot` = fpga and `pdk` = other. The pilot must prove functional correctness (WL-17: bit-exact against the golden model on the WL-01 and WL-03 models) before partners commit a tape-out. A tape-out by this project would cost masks and a shuttle slot that no adopter needs.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | FPGA pilot on a mid-range Kintex UltraScale+ board; production on the partner's node | Cheapest proof of correctness; partners can reproduce it; no masks | No power or area data from the pilot | nre-cost-model.md: USD 638.16 K pilot [S2] |
| B | Open-shuttle test chip on an open PDK | Real silicon power data | Old node gives misleading power and area for a modern-node product; adds a tape-out cycle | Judgement [A1] |
| C (do nothing) | Release RTL without a pilot | Lowest cost | Adopters carry all correctness risk; adoption falls | RISK-007 |

## Decision

We choose option A because it proves correctness for every adopter at the lowest cost, and power and area targets belong to the partner's node, where the S3 budget sets them as IP-level targets with node assumptions.

## Consequences

- Positive: no mask or shuttle cost in this project; FPGA kit doubles as the partner evaluation kit.
- Negative and accepted trade-offs: power and area targets in S3 rest on node assumptions until the partner's first silicon.
- Follow-ups: S3 power and area requirements state the node class as a condition; RISK-008 tracks board fit and price.
- How to revisit: a partner asks for a reference test chip, or the FPGA cannot hold the full configuration.

## Assumptions

- [A1] An open-PDK node is several generations behind the partner's node, so its power and area do not transfer.

## Sources

- [S1] Project Wren concept brief, concept date 2025 (project input `brief.md`).
- [S2] Project file `docs/business/nre-cost-model.md`, revision r1 (2026-12-14).
