# ADR-0001: Test-chip process and shuttle

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager, chief-architect (program-manager for shuttle logistics)
- Stage: S1
- Related: IDEA-02, RISK-007, RISK-008, REQ-PROC-002, SPEC-501

## Context

The brief requires the default configuration to be taped out in the lab's student test chips through shared shuttle runs on an academic budget [S1]. The harness was initialised with `--pdk ihp-sg13g2`, the only kind of value `npu-state init` accepts (open PDKs), but no open PDK existed at the 2019 concept date [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Lab's shared research test chip on a commercial 16 nm-class FinFET node via university MPW | Matches the brief; realistic clock and area for a host-plus-accelerator tile | PDK under NDA; MPW price not verified | [S1], [A2] |
| B | Separate university MPW on a 28 nm-class node | Independent of the lab's calendar | Lower clock and density; extra board and package effort | [A3] |
| C | Open PDK (IHP SG13G2), as the harness default | Open flow | Did not exist in 2019 | [A1] |
| D (do nothing) | FPGA-only evaluation | Cheapest | No silicon evidence, which the brief's success criteria need | [S1] |

## Decision

We choose option A, with B as backup, because it is the lab's existing tapeout channel and the only option that gives silicon evidence on a node representative of SoC research at the concept date.

## Consequences

- Positive: area and clock results on a modern node; shared packaging and boards.
- Negative and accepted trade-offs: the PDK and its numbers stay out of the repository (NDA); the state file's PDK flag stays `ihp-sg13g2` and is wrong for this project (RISK-008).
- Follow-ups: REQ-PROC-002 and SPEC-501 cite this ADR; RISK-007 tracks the slot.
- How to revisit: if the lab changes node or an open PDK of comparable density becomes available.

## Assumptions

- [A1] Open PDKs (SKY130, GF180MCU, IHP open PDK) were released after 2019; judgement, not re-verified in this run.
- [A2] USD 15,000 per mm2 university MPW price on a 16 nm-class node; not read on a primary page `[unverified]`.
- [A3] A 28 nm-class node gives lower clock and density than 16 nm-class FinFET at the same area; general scaling judgement.

## Sources

- [S1] Project Heron concept brief, concept date 2019 (project input `brief.md`).
