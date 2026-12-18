---
name: architecture-spec-writer
description: Use when S4 has selected a candidate and design point and the architecture must be written down at block level - blocks with their functions, interfaces and requirements, the memory hierarchy, the hardware-software partition and a block diagram - when docs/architecture-and-plan/architecture/architecture-spec.md is created or edited, or when someone asks which block carries a requirement or what runs in hardware versus software.
when_to_use: Trigger phrases include "architecture spec", "block diagram", "block table", "HW/SW partition", "which block", "selected design point".
paths:
  - docs/architecture-and-plan/architecture/architecture-spec.md
---

# Architecture specification (S4)

## Purpose

Write the architecture of the selected candidate at block level, so S5 can refine every block and every requirement has a home. The spec names the selected design point, lists every block with its function, interfaces and the `REQ-` IDs it carries (the allocation that `npu-trace allocation` reports), the memory hierarchy, and what runs in hardware, firmware, software or on the host. Owner: `chief-architect` (contract §8); `memory-hierarchy-sizing` and `noc-and-interconnect` supply their rows.

**Other SoCs:** the same three tables describe any SoC: CPU cores, accelerators, memories, peripherals and IO as blocks; TCMs, caches and flash in the Memory table; boot ROM, firmware and drivers in the partition.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `profile`, `pdk`, `tile`, `automotive`.
- `docs/architecture-and-plan/architecture/architecture-selection.md` (the Selected candidate and its ADR), `design-space.md` (the `Yes` design point), `roofline.md`, `performance-model.md`, `numerics.md`, `isa.md`, `sota-survey.md`.
- Frozen, read only: `docs/product-research/requirements/srs.md`, `ppa-budget.md`, `power-states.md`, `interfaces.md`, `target-spec-sheet.md`.
- `${CLAUDE_SKILL_DIR}/templates/architecture-spec.md`.

## Outputs

`docs/architecture-and-plan/architecture/architecture-spec.md`, document `{{DOC_PREFIX}}-AP-ARCHITECTURE-SPEC`, Owner `chief-architect`, with a line `**Selected design point:** DP-NN` and three machine tables (contract §4.1):

```text
| ID | Block | Function | Interfaces | Req |
| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| Function | Partition | Block | States | Rationale |
```

| Table | Rules |
| --- | --- |
| Block | ID `BLK-<slug>`, unique; Req one or more `REQ-` IDs; every `BLK-` cited anywhere in stage 2 is defined here |
| Memory | Block a `BLK-` ID or `—`; Size and Bandwidth numbers; Req `REQ-` IDs |
| Partition | Partition `HW`, `FW`, `SW` or `Host`; Block a `BLK-` ID or `—`; States the frozen `power-states.md` states the function runs in, comma-separated (at least one when Block is a `BLK-`; `—` for a host or offline function) |

Plus a Mermaid block diagram (draw.io for detailed figures), an overview, the interconnect section, `## Sources`, `## Assumptions` and, last, `## Revision history`.

## Procedure

1. **Read the state and the decision.** Run `npu-state show --json`. Confirm the Selected candidate in `architecture-selection.md` and the `Yes` row of `design-space.md` name the same design point; if not, stop and ask the chief architect to reconcile them.
2. **Start the file** from `${CLAUDE_SKILL_DIR}/templates/architecture-spec.md`: control table (Document `{{DOC_PREFIX}}-AP-ARCHITECTURE-SPEC`, Version `0.1`, Status `Draft`, today, Owner `chief-architect`), the selected-design-point line, first revision row.
3. **List the blocks.** Derive them from the candidate's references and techniques and from the ISA (every command's block must exist): compute array, nonlinear engines, SRAM, DMA and scheduler, memory controller, host interface, control core, and the security, debug and power-management blocks the SRS needs. Use the same block names as the PPA budget where the block is the same, so S5's block budgets roll up. Check every area leaf of the frozen `docs/product-research/requirements/ppa-budget.md` (pilot and production trees): each must map to at least one `BLK-` block (the IO and seal ring, clocking and test logic included), or S5's block budget finds the gap after G3, when adding a block needs an ECO. In the **Interfaces** cell name, for every command of `isa.md` the block executes, where its operands come from and where its result goes (a block, a memory level or a pin group of `interfaces.md`): a command whose block has no interface to its data cannot be built, and G4 `isa_delivered` and G4-H2 look for that path in the S5 ports and registers.
4. **Allocate the requirements.** Put every `Must` requirement of areas `PERF`, `PWR`, `AREA`, `MEM`, `NUM`, `IF` and `CLK` in the Req cell of the block (or Memory, Numerics, ISA or KPI row) that carries it. Run `npu-trace allocation` and fix every unallocated requirement or dangling `BLK-`.
5. **Write the memory hierarchy** with `memory-hierarchy-sizing`: the selected point's SRAM and DRAM rows, and any other level with its holder and bandwidth.
6. **Write the partition.** Every function the workloads need appears once: in hardware (which block), firmware, software or on the host, with the reason. A function moved to the host needs its cost in `isa.md`. Fill **States** with every frozen `power-states.md` state in which the function must run (a keyword front end runs in `Run` and `Listening`, a wake decision in every low-power state it wakes from). G3 checks the names against the power-state table; at G4, `power_intent_valid` checks that the block's power domain is on in each of them (G3-H19). A firmware or software fallback on a core that a state turns off is a contradiction: change the partition or name the block that stays on, and say which.
7. **Draw the block diagram** in Mermaid, using the `BLK-` IDs as node labels.
8. **Define the pilot** when the project has one, in a section `Pilot`: the subset of blocks and commands it carries, its clock and throughput against what its host port can deliver (bits per transaction over the port's bit rate), the pins it uses from the pin map of `interfaces.md`, and what it does not prove. A safety or wake requirement with a time bound names the interval and the block that counts it (G3-H18, G3-H20).
9. **Record decisions.** The selection ADR already exists; add an ADR (`decision-record`) for any further architectural choice made here (for example the control core or the interconnect topology) and for any change to a budget or a pilot limit, and cite it: a changed number recorded only in a `RISK-` row is not a decision. Put every `Proposed` ADR to the user before the gate; G3 `adrs_decided` fails while a document cites one that is not `Accepted`.
10. **Record the review.** Add a Sign-off table (`| Role | Scope | Date | Note |`) with the dated `chief-architect` review, Scope `architecture` (other reviewers add rows with their scope, such as `performance-model`); G3 does not require it, the reviewer reads it for G3-H13.
11. **Generate the allocation report:** `npu-trace allocation --write` (with `/soc:arch`).

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/architecture/architecture-spec.md
npu-trace allocation
npu-trace evidence docs/architecture-and-plan/architecture/architecture-spec.md
npu-gate check G3
```

- G3 `arch_spec_valid`: the three tables, the selected `DP-` named in prose and equal to design-space.md's `Yes` row, every cited `BLK-` defined, every Partition state a state of `power-states.md`.
- G3 `kpis_met`: the design points model the engine whose commands `isa.md` lists, so the requirements on those blocks tie the `Yes` point to the clock and MAC count the frozen spec sheet states for them; put the clock requirement (`REQ-CLK-`) on the block that runs at it. Only the engine clock binds (the fastest non-interface frequency row on a block with a data-transforming command); an interface clock (`Interfaces` category or `REQ-IF-` only) never does.
- G3 `allocation_complete`: every `Must` requirement of the listed areas is allocated and `allocation.md` is current (`npu-trace allocation --write`).
- G3 `adrs_decided`: every `ADR-` the S4 documents cite has a record whose Status is `Accepted`. Only the user accepts one.
- Every command of `isa.md` has, in its block's Interfaces cell, a source for its operands and a destination for its result.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; numbers from the model cite their `RUN-` ID. Cite another document by its document ID or a row ID (`DP-03`, `REQ-PERF-001`), not by version.
- **A spec for a different point.** Writing the spec before the selection is final, then changing the point, leaves numbers that disagree with design-space.md; G3 checks the selected `DP-`.
- **Blocks that no requirement needs, requirements no block carries.** Both show up in `npu-trace allocation`; fix them here, not in S5.
- **New block names.** S5 sub-blocks, ports, registers, clocks, power domains and budgets all cite these `BLK-` IDs; rename only before G3.
- **No partition reason.** "Software" without a reason invites a late surprise in decode latency.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §3 (allocation chain), §4.1 (Block, Memory, Partition tables), §6 (`arch_spec_valid`, `allocation_complete`), §7 (`npu-trace allocation`).
- ISO/IEC/IEEE 42010:2022, architecture description: https://www.iso.org/standard/74393.html
- N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017 (block-level description of an inference accelerator): https://arxiv.org/abs/1704.04760
