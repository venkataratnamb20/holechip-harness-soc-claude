---
name: uarch
description: Use when the user runs /soc:uarch to start or resume S5, micro-architecture - sub-blocks and frozen ports, the register map and its SystemRDL, clocks, resets and clock-domain crossings, the power intent and its UPF draft, block budgets, and the verification, DFT and physical-design plans. Needs G3 passed. Ends with the G4 check. User-invoked only.
argument-hint: "[block] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-trace validate *) Bash(npu-trace evidence *) Bash(npu-trace allocation*) Bash(npu-gate check *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/scripts/budget_rollup.py *)
---

# /soc:uarch — S5 micro-architecture

## Purpose

Refine the frozen G3 architecture into the plan S6 implements: sub-blocks and frozen ports, the software-visible registers, clocks, resets and crossings, power domains with a UPF draft, block budgets that roll up under the S3 budget, and the verification, DFT and physical-design plans. S5 ends at gate G4 Micro-architecture review ("features final, registers defined, ports frozen"). Lead subagent: `soc:rtl-designer`; accountable: `soc:chief-architect`; supporting: `soc:dv-engineer`, `soc:dft-engineer`, `soc:physical-design-engineer`.

**Other SoCs:** same files and gate. A microcontroller's blocks are its CPU subsystem, memories and peripherals; an IP block without power gating has one always-on domain; an `fpga` pilot keeps the DFT plan as production intent.

**Shuttle pilot plus production.** When `design-space.md` has a `Pilot` design point, the pilot is usually a slice of the production blocks. The S5 documents describe the production die and mark what the pilot builds: a pilot sub-block keeps its production `BLK-` ID and says so in its Function cell; every `BLK-` has an area row in `Area (pilot)` or `Area (production)` (cell area: synthesised standard cells plus hard-macro outlines, without placement whitespace), so a block the pilot does not build needs no zero-area pilot row; a DFT row the pilot does not carry starts its Approach with `Deferred` or `Not in pilot` and may have Target `n/a`; `power-intent.md` and `constraints/upf/top.upf` are the production die's, and the optional `constraints/upf/pilot.upf` (linted, not gated) describes the pilot die; the PD plan sizes the die whose area tree the gate checks and shows the other die's fit in its area-fit section.

## Inputs

- Arguments: `$ARGUMENTS` (`[block]` limits this run to one `BLK-` block, for example `BLK-mac-array`: the subagents update only its rows, and validation still checks the whole set; free text adds focus).
- `.npu/state.json` via `npu-state show --json`: `pilot`, `pdk`, `shuttle`, `tile`, `automotive`, frozen paths, open ECOs.
- Frozen and read only after G3: `docs/architecture-and-plan/architecture/**` (architecture spec with the Block table and the selected design point, ISA, numerics, golden model, design space, KPIs), `perf/**` and `model/**`. Frozen since G2: `docs/product-research/**` (SRS, PPA budget, power states, interfaces).

## Outputs

| Order | Path | Skill | Owner | Machine tables |
| --- | --- | --- | --- | --- |
| 1 | `docs/architecture-and-plan/micro-architecture/microarch-spec.md` | microarch-spec-writer | rtl-designer | Sub-block, Port |
| 1 | `docs/architecture-and-plan/micro-architecture/clock-reset.md` | clock-reset-cdc | rtl-designer | Clock, Reset, CDC |
| 1 | `docs/architecture-and-plan/micro-architecture/power-intent.md` and `constraints/upf/top.upf` | low-power-upf (`upf_draft.py`) | rtl-designer | Power-domain, UPF |
| 2 | `docs/architecture-and-plan/micro-architecture/register-map.md` and `rtl/regs/*.rdl` | register-map (`regmap.py`) | rtl-designer | Register |
| 2 | `docs/architecture-and-plan/micro-architecture/block-budget.md` | block-budget | rtl-designer | Budget |
| 3 | `docs/architecture-and-plan/micro-architecture/verification-plan.md` | verification-plan | dv-engineer | VP |
| 3 | `docs/architecture-and-plan/micro-architecture/dft-plan.md` | dft-architecture | dft-engineer | DFT |
| 3 | `docs/architecture-and-plan/micro-architecture/pd-plan.md` | physical-design-plan | physical-design-engineer | PD |
| 4 | `docs/architecture-and-plan/allocation.md` | `npu-trace allocation --write` | chief-architect | generated |
| any | `docs/decisions/ADR-NNNN-<slug>.md` | decision-record | chief-architect | none |

Every Markdown file above except the generated `allocation.md` carries the document control table (`<PREFIX>-AP-<FILE>`, with the prefix from the project's `CLAUDE.md`) and a revision history (`docs_versioned`, checked at G4).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/soc:init`.

2. **Check the entry gate.** Run `npu-state begin S5 --command /soc:uarch`. A rerun of an interrupted `/soc:uarch` resumes. If it refuses, show the reason and stop: S5 needs G3 passed (`/soc:arch`, then `/soc:gate G3`); a different active command must finish or be ended (`npu-state end`) first; after G4, S5 is closed and `docs/architecture-and-plan/**` changes only through an ECO the user approves. While G3 is open, do not write S5 documents without the stage: every fix G3 asks for reaches into them. Only when the user asks in this conversation for a pre-draft, knowing G3 is open, write one outside the stage; say in each revision row that it is a pre-draft, tell the user that G4 `issued_after_architecture` fails until G3 has passed and each document is re-issued (a new version dated on or after the G3 decision, with the changes G3 asked for), and re-run `/soc:uarch` after G3.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result; do not write their files yourself meanwhile. Common rules for every brief: the contract's exact headers (`${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2); every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-AP-<FILE>`, version `0.x`, status `Draft`) and ends with `## Revision history`; every `Block` cell is a `BLK-` ID from the frozen Block table; every number tagged `[S#]` or `[A#]`; no `TBD`, `TBC`, `TODO`, `XXX` or lone `?`; run `npu-trace validate <file>` after each file; the S4 documents under `docs/architecture-and-plan/architecture/` are frozen and read only (a needed change there is an ECO for the user); never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/`. When `$ARGUMENTS` names a block, each brief limits the work to that block's rows.
   1. **`soc:rtl-designer`** (`subagent_type: "soc:rtl-designer"`). Brief: user arguments "$ARGUMENTS"; agree the clock and power-domain names first; write `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (sub-blocks and ports of every `BLK-` block), `docs/architecture-and-plan/micro-architecture/clock-reset.md` (every crossing with a synchronizer: a reset for every block on each of its clocks, a row for every asynchronous input, buses on a handshake or FIFO, the return path of every cross-clock bus) and `docs/architecture-and-plan/micro-architecture/power-intent.md` (states from `power-states.md`; the production die's domains; an entry and exit sequence for every state); every command of `isa.md` reaches its block through a port or register that names it, with a path for its operands and its result (G4 `isa_delivered`); then run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py` to write `constraints/upf/top.upf` (a switchable domain with Retention `none` gets no `set_retention`), and, for a pilot die with its own supplies, `constraints/upf/pilot.upf` as the low-power-upf skill says. Report blocks, ports, clocks, crossings and domains.
   2. **`soc:rtl-designer`** again. Brief: write `docs/architecture-and-plan/micro-architecture/register-map.md` from `isa.md` and run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py` (writes `rtl/regs/*.rdl`); write `docs/architecture-and-plan/micro-architecture/block-budget.md` with roots copied from the S3 PPA budget and an `Area (pilot)` or `Area (production)` row per block in cell area, checked with `budget_rollup.py`; every S3 power-state root (power, energy, current, entry or exit time) split by block or listed under `## Roots not split`; for an open-shuttle pilot the Pilot cell-count table (flops, gates and macros per pilot block, counted from the registers and buffers the documents define) with each pilot leaf at or above its floor. Report registers per block, the budget headroom and the pilot's counted area against the tile.
   3. **`soc:dv-engineer`** (`subagent_type: "soc:dv-engineer"`). Brief: write `docs/architecture-and-plan/micro-architecture/verification-plan.md`: a row for every block and every testable `Must` requirement, golden-model vectors as the reference, formal properties for the clock crossings; for an open-shuttle pilot, a Stage `S6` row for every pilot block and a bit-exact row against the golden vectors for every pilot block that computes, each one a test the pilot's own ports can run. Report uncovered requirements and any row that needs hardware the pilot lacks.
   4. **`soc:dft-engineer`** (`subagent_type: "soc:dft-engineer"`). Brief: write `docs/architecture-and-plan/micro-architecture/dft-plan.md`: scan and JTAG rows for a shuttle or commercial pilot (a row the pilot cannot carry, such as a TAP on a tile without spare pins, starts its Approach with `Deferred` or `Not in pilot` and may have Target `n/a`), ATPG targets, memory test; for the pilot, the scan area from the counted flops, whether the shuttle flow inserts chains, a test-mode entry that is not a flop on the chain, and scan pins taken from the frozen pin map. Report pin and area cost for the block budget.
   5. **`soc:physical-design-engineer`** (`subagent_type: "soc:physical-design-engineer"`). Brief: write `docs/architecture-and-plan/micro-architecture/pd-plan.md`: die area from the state's tile (or the estimate), utilisation, clock, macros, power grid, flow; check the area fit against `block-budget.md`. If it does not fit, report the shortfall and stop for the chief architect.
   6. **`soc:chief-architect`** (`subagent_type: "soc:chief-architect"`). Brief: review the eight documents against the frozen architecture and budget as the accountable owner; record ADRs for choices the S5 documents make (power-domain split, pin sharing for test, a tile change); run `npu-trace allocation --write` and resolve unallocated requirements with the owners. If an area does not fit, decide the cut (in S5 files) or tell the user an ECO on a frozen S4 or S3 document is needed; open none yourself.

4. **Validate.**

   ```bash
   npu-trace validate docs/architecture-and-plan/micro-architecture/microarch-spec.md docs/architecture-and-plan/micro-architecture/register-map.md docs/architecture-and-plan/micro-architecture/clock-reset.md docs/architecture-and-plan/micro-architecture/power-intent.md docs/architecture-and-plan/micro-architecture/block-budget.md docs/architecture-and-plan/micro-architecture/verification-plan.md docs/architecture-and-plan/micro-architecture/dft-plan.md docs/architecture-and-plan/micro-architecture/pd-plan.md
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --check
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py --check
   npu-trace allocation --write
   npu-gate check G4
   ```

   If anything is red, send each failing line to its owner (micro-architecture, registers, clocks, power, budget: rtl-designer; verification plan: dv-engineer; DFT plan: dft-engineer; PD plan: physical-design-engineer; allocation: chief-architect) and re-run, at most three rounds; then report what is still red. `frozen_intact` fails if a frozen S3 or S4 file changed without an open ECO.

5. **Close.** Run `npu-state end`. Tell the user: files written; blocks, ports and registers counted; clocks, crossings and power domains; the block-budget headroom and the area fit; uncovered requirements if any; ADRs created, and every one still `Proposed` with its one-line decision for them to accept or reject (G4 `adrs_decided`; never accept one for them); the `npu-trace allocation` and `npu-gate check G4` results; the assumptions they should confirm. Then suggest `/soc:gate G4` (default `auto`: they answer the human-judgement items, because G4 freezes `docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl` (the generated SystemRDL; S6 adds the generated register RTL beside it); the documents are then approved, committed and tagged) or `/soc:gate G4 --mode review` for an independent review first.

## Quality checks

```bash
npu-trace evidence docs/architecture-and-plan/micro-architecture
npu-trace validate
npu-trace allocation
npu-gate check G4
```

## Pitfalls

- **Editing frozen S4 documents.** A missing block, register source or clock in the architecture is an ECO the user approves, not a quiet edit; `frozen_intact` catches it.
- **Names that disagree** between the micro-architecture, clock-reset and power-intent files; agree them first.
- **Hand-edited generated files** (`rtl/regs/*.rdl`, `constraints/upf/top.upf`): regenerate from the tables instead.
- **Ports change after G4** only through an ECO; finish the review before recording the gate.
- **Area that does not fit** the tile is found here, not in S10; cut or change the tile through the chief architect.
- **A pilot nobody could build or test.** The pilot is the first thing S6 builds: its ports must use the pins of the frozen pin map, its commands must have a way in and a way out, its area must stand on counted cells, and its verification rows must run on it. G4 checks the form of each (`isa_delivered`, `block_budget_valid`, `verification_planned`); the reviewer traces the rest (G4-H2, G4-H6 to G4-H8).
- **Pre-drafting S5 while G3 is open** without the user asking for it. `npu-state begin S5` refuses for a reason, and G4 `issued_after_architecture` fails on documents dated before the G3 decision.

## References

- Phase 2 interface contract (§2, §4.2, §6, §8, §9; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 1 interface contract (§5 state, §7 CLIs, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Plan, S5 row and G4 exit check: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
