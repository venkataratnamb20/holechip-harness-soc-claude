---
name: block-budget
description: Use when S5 splits the frozen S3 PPA budget roots into budgets per architecture block - area, power and other additive caps for every BLK- block, each tree rolling up under its S3 root with margin - or when docs/architecture-and-plan/micro-architecture/block-budget.md is created, edited or reviewed.
when_to_use: Trigger phrases include "block budget", "per-block area", "per-block power", "budget roll-up", "area per block", "power per block".
paths:
  - docs/architecture-and-plan/micro-architecture/block-budget.md
---

# Block budget (S5)

## Purpose

Give every architecture block its share of the chip's area and power before RTL, so S6 synthesis and S10 layout have a number to meet and the gate can see the design still fits. The trees reuse the Phase 1 Budget table: each root repeats a row of the frozen S3 PPA budget (same Block and Metric, a budget no larger) and the children are the `BLK-` blocks of the frozen G3 architecture. G4's `block_budget_valid` checks the roll-ups, the tie to S3 and that every block has an area row; the physical-design plan then checks the die fits the tile.

**Area basis.** Every area budget in this file is **cell area**, not placed area: the synthesised standard-cell area of the block plus the outline area of its hard-macro instances (SRAM macros, PHYs, analog), without placement whitespace, routing channels or the pad ring. The physical-design plan divides the sum of the leaves by its utilisation to get the die area (`Die area × Utilisation / 100 ≥` the leaves). The S3 roots are die or tile outlines (placed area), so cell-area children always leave room under them; an S3 leaf written as placed area converts to cell area by multiplying by the planned utilisation (say so in `## Assumptions`).

**Shuttle pilot plus production.** The pilot is usually a slice of the production blocks. Every `BLK-` needs an `Area (pilot)` or an `Area (production)` row: a block the pilot builds sits in the pilot tree (and also in the production tree when the production root is budgeted here), a block only the production die has sits in the production tree. Never write zero-area pilot rows for blocks the pilot does not build. Keep the two trees in separate sections.

The `rtl-designer` writes the file; the `chief-architect` owns the numbers.

**Other SoCs:** the same trees work for any SoC; a microcontroller budgets its CPU subsystem, memories and peripheral blocks, and adds a leakage tree when it runs from a battery.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (a shuttle pilot adds the `Area (pilot)` tree for the blocks it builds), `tile`.
- `docs/product-research/requirements/ppa-budget.md` (frozen at G2): the root rows to repeat and their margins.
- `docs/architecture-and-plan/architecture/architecture-spec.md` and `design-space.md` (frozen at G3): the blocks and the area and power of the selected design point (`Yes`) and of the pilot's point (`Pilot`).
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`: the sub-blocks behind each block's estimate.
- `${CLAUDE_SKILL_DIR}/templates/block-budget.md`: template; `${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/scripts/budget_rollup.py`: the roll-up checker.

## Outputs

`docs/architecture-and-plan/micro-architecture/block-budget.md` (Document `{{DOC_PREFIX}}-AP-BLOCK-BUDGET`, Owner `rtl-designer`) with one section per tree (`## 1. Area (pilot)`, `## 2. Power (pilot)`, …), a roll-up line under each table, `## Sources`, `## Assumptions` and `## Revision history`.

Budget table (exact Phase 1 header, phase2-contract §4.2):

```text
| Block | Metric | Budget | Unit | Margin | Parent | Req |
```

| Column | Rule |
| --- | --- |
| `Block` | Root: the S3 budget row's Block; children: `BLK-` IDs, or `off-chip: <what>` for a part of the root no block of the die holds (external DRAM, regulator losses, a module PHY) |
| `Metric` | `<Quantity> (pilot)` or `<Quantity> (production)`, equal to the S3 root's metric |
| `Budget` | One number with a tag; a root is at most the S3 row's budget |
| `Margin` | Absolute or a percentage; reserve held at that level |
| `Parent` | `—` for the root, else the root's Block |
| `Req` | One or more `REQ-` IDs |

Pilot cell-count table (open-shuttle pilot; phase2-contract §4.2), one row per `Area (pilot)` leaf:

```text
| Block | Flops | Gates (NAND2) | Macros (um2) | Basis |
```

`Flops`: every state bit held in flops or latches. `Gates (NAND2)`: NAND2 equivalents of the combinational logic. `Macros (um2)`: hard-macro outlines. `Basis`: the tag of the count's arithmetic. Also `## Roots not split` when an S3 power-state root has no block split: one line per root, its Metric then the reason.

## Procedure

1. **Read the state, the S3 budget and the architecture.** Copy `${CLAUDE_SKILL_DIR}/templates/block-budget.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-BLOCK-BUDGET`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **Pick the trees**: area and power for the pilot's blocks when the pilot is a shuttle, and for the production die's blocks (at least the area of every block the pilot does not build). **Every S3 root of a power state is a tree too**: go down the S3 power-state table and, for each state, find the S3 budget roots that cite its requirement in a power, energy, current or time unit (the state's power, its entry and exit latencies): Idle, Standby, Retention and Off as well as the active state. Split each by block (which block burns the idle power, which performs each step of the entry sequence), or name its Metric under `## Roots not split` with a reason a reviewer will accept (`- Off exit latency (production): set by the host's power sequencing; no block of the die holds a step.`). G4 `block_budget_valid` fails a state root that is neither.
3. **Copy each root** from the S3 budget (Block, Metric, Budget, Unit, Margin, Req). Never raise it: a root above its S3 row needs an ECO on the frozen budget.
4. **Split the root over the `BLK-` blocks**, from the design point's area and power model and the micro-architecture, in cell area; tag every number. Every block gets an `Area (pilot)` or an `Area (production)` row.
5. **Count the pilot bottom-up; never carry an S3 estimate into a leaf.** For every `Area (pilot)` leaf, count from the micro-architecture and write a Pilot cell-count row:
   - **Flops**: every register, accumulator, pipeline stage, buffer word and table entry kept in flops or latches (lanes × width, words × bits), plus the control state;
   - **Gates (NAND2)**: multipliers (about width_a × width_b full adders, each about six NAND2), adders, comparators, and above all multiplexers: reading one of N words of W bits costs about N × W NAND2 equivalents; dividers, square roots and lookup tables are not free;
   - **Macros (um2)**: the outline of each hard macro.

   Cost the count with the PDK's cell areas, the ones `npu-eda synth` estimates with (`PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/lib python3 -c "from npu_harness import edasynth; print(edasynth.CELL_AREAS)"`; sky130: NAND2 3.75, flop 20.02, latch 15.01, 2:1 mux 11.26 µm²; IHP SG13G2: 7.26, 48.99, 30.84, 18.14; GF180MCU: 10.98, 63.66, 43.90, 28.54). `Flops × flop + Gates × NAND2 + Macros` is a floor: no clock tree, no buffers, no scan. G4 fails a leaf below its floor; set the leaf above it with the margin the PD plan's utilisation and the G5 tile headroom need, and add the scan multiplexers of the DFT plan (about one mux per scanned flop) to the pilot total. If the count does not fit the tile, the pilot shrinks now (fewer lanes, a shared multiplier, a smaller buffer) through an ADR, not in S6.
6. **Show the arithmetic** under each table and run `budget_rollup.py`.
7. **Hand the leaves** to the physical-design plan (area fit) and to S6 (synthesis targets).

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/block-budget.md
python3 ${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/scripts/budget_rollup.py docs/architecture-and-plan/micro-architecture/block-budget.md
npu-gate check G4
```

- `budget_rollup.py` reports 0 errors: children sum to at most the root minus its margin.
- Every root equals an S3 budget row's Block and Metric with a budget no larger (G4 `block_budget_valid`).
- Every `BLK-` block has an `Area (pilot)` or an `Area (production)` row (G4 `block_budget_valid`), and no block has a zero-area row.
- Every S3 power-state root (power, energy, current or latency) is split by block or named under `## Roots not split`; for an open-shuttle pilot every `Area (pilot)` leaf has a Pilot cell-count row and is at or above its floor at the PDK's cell areas (G4 `block_budget_valid`, 0.7.0).
- Every number carries a tag; G4's `docs_versioned` passes.

## Pitfalls

- **Raising a root** to make the children fit: the S3 budget is frozen; cut the design or open an ECO.
- **Blocks without area rows** leave the physical-design fit unchecked.
- **Copying the S3 leaves**: the S3 leaves were functional groups; S5 leaves are the architecture's blocks.
- **Off-chip parts of a module root.** A module power root holds DRAM devices and regulator losses that no `BLK-` carries: write them as `off-chip: LPDDR4X devices`, `off-chip: regulator losses` under the root (each name once per metric). They count in the roll-up but are not blocks and take no die area in the PD fit; any other non-`BLK-` name fails G4 `block_budget_valid`.
- **Mixing pilot and production** numbers in one tree.
- **Placed area as a leaf.** A leaf that already includes whitespace is counted against the utilisation twice by the PD fit; budget cell area.
- **Zero-area pilot rows** for blocks the pilot does not build: put those blocks in the production tree instead. An `Area (pilot)` row makes a block a pilot block: G4 then wants a Stage S6 verification row for it and G5 judges its RTL.
- **Pilot leaves that are S3 estimates.** The one tile built from such leaves measured 23,750 µm² for a MAC slice budgeted at 19,924 and 16,440 for an AES core budgeted at 9,009, with scan multiplexers at almost three times their allowance: 98.8 % of the limit before scan. A flop count would have shown it at S5.
- **A count that forgets the read path.** A 384-byte buffer read eight bits at a time needs a multiplexer of about 3,000 gate equivalents per output bit, more than the storage's decoders.
- **A power state with no budget.** Idle, Standby and Off roots left at S3 level leave nobody accountable for the leakage of each block in that state.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2 (Budget table in block-budget.md), §6 (G4 `block_budget_valid`).
- Phase 1 contract, Budget table: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §4.
- Tiny Tapeout Sky130 block outlines: https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/sky130A/tile_sizes.yaml
