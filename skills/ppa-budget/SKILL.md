---
name: ppa-budget
description: Use when splitting the chip's top-level performance, power and area requirements into block budgets with margins at S3 (or refining them at S4), when docs/product-research/requirements/ppa-budget.md is created or edited, when a block owner asks how much power, idle or retention power, area, latency, cycles, SRAM or DRAM bandwidth a block may use, or when a roll-up must be checked (children sum within parent budget minus margin) for the pilot and the production target.
when_to_use: Trigger phrases include "PPA budget", "power budget", "area budget", "block budgets", "margin", "roll-up", "does the budget close", "SRAM density".
paths: docs/product-research/requirements/ppa-budget.md
---

# PPA budget (S3)

## Purpose

Turn the top-level performance, power, area and memory requirements in the SRS into trees of block budgets, each with a stated margin, so that every block owner in S4 to S11 knows its cap and every cap traces to a `REQ-` ID. The budget comes right after the SRS: the power-state and interface specs read their numbers from it (idle and retention power, SRAM sizes, DRAM bandwidth), and the spec sheet repeats its roots. The `chief-architect` owns the numbers (contract §8). The trees are built for the **production** target and for the **pilot**, at the same block structure, as far as the project has each.

The skill ships a checker, `scripts/budget_rollup.py`, that parses the Budget tables, builds one tree per metric, and reports roll-up, margin, structure, unit, metric-name, Req and evidence-tag problems.

**Other SoCs:** the method is unchanged; only the blocks change (for a secure microcontroller: CPU core, flash, SRAM, crypto, peripherals, analog, IO ring) and performance becomes cycles or latency per use case instead of per token. Add a logic-size tree in kGE when size or readability is a success criterion.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (open-shuttle, fpga, commercial-shuttle or none), `business_model`, `as_of` (the concept date for anchor research), `pdk` (default `sky130`), `tile` (`{"mode": "estimate"}`, or `{"mode": "fixed", "tiles": "2x2"}` or `{"mode": "fixed", "area_mm2": …}`, optional `slots`), `profile`.
- `docs/product-research/requirements/srs.md`: the `REQ-PWR-*`, `REQ-AREA-*`, `REQ-PERF-*`, `REQ-MEM-*` and `REQ-CLK-*` rows whose numbers become tree roots.
- `docs/product-research/concept/workload-catalogue.md`: `WL-` settings (model, precision, sequence lengths, batch) that latency, bandwidth and memory budgets are computed for.
- `docs/product-research/concept/nre-cost-model.md` and the `shuttle-selection` output: shuttle, tile count and die-size targets.
- `docs/product-research/competition/benchmarks.md` and `docs/product-research/competition/scorecard.md`: sanity checks against normalized competitor figures.
- `${CLAUDE_SKILL_DIR}/templates/ppa-budget.md`: the template with pilot and production example trees and a technology-anchor table.
- `${CLAUDE_SKILL_DIR}/references/pdk-anchors.md`: dated, cited standard-cell, SRAM-macro and IO-cell dimensions for sky130 (the default PDK), IHP SG13G2 and GF180MCU, the Tiny Tapeout tile geometry for every PDK (the plugin's one source), the die-area method, and Low-confidence anchors for 16/12 nm and 5/4 nm class commercial nodes.

## Outputs

`docs/product-research/requirements/ppa-budget.md` (contract §2), holding one Budget table per metric with this exact header (contract §4):

```text
| Block | Metric | Budget | Unit | Margin | Parent | Req |
```

| Column | Rule |
| --- | --- |
| `Block` | Block name, unique within its metric. Use the same names in the pilot and production trees where the block is the same. |
| `Metric` | `<Quantity> (<scope>)`, scope `pilot` or `production`, for example `Power (pilot)`. Each distinct value is one tree. |
| `Budget` | One non-negative number and its tags, nothing else: `20 [A4]`. No unit words, no percentage. |
| `Unit` | One unit per metric (`mW`, `µm²`, `mm²`, `kGE`, `cycles`, `ms`, `MB`, `KiB`, `GB/s`, `mJ/token`). |
| `Margin` | Reserve held at this level: an absolute value in the unit (`2 [A2]`) or a percentage of the row's own budget (`10% [A2]`); `0` or `—` for none. |
| `Parent` | Another `Block` of the same metric; `—` for the single root. |
| `Req` | One or more `REQ-` IDs, comma-separated: the requirement that sets the cap (root) or that the block serves. |

The file starts with the H1 and the document control table (phase1-update-1 §4), Document `{{DOC_PREFIX}}-PR-PPA-BUDGET`, Owner `chief-architect`:

```text
| Document | Version | Status | Date | Owner |
```

It also holds a tile-fit note at the top of `## 2. Pilot tile budgets`, a `## 4. Technology anchors` table, a roll-up summary pasted from the checker, `## Sources`, `## Assumptions` and, last, `## Revision history` (`| Version | Date | Author | Change |`, a row for the current Version; ECOs are named in the Change cell). The checker reads only Budget tables, so the control and revision tables do not disturb it.

Trees the later S3 skills consume:

| Tree | Read by | For |
| --- | --- | --- |
| `Power (<scope>)` | power-state-spec, target-spec-sheet | Active-state power, spec-sheet power row |
| `Idle power (<scope>)` | power-state-spec | Idle and clock-stopped states (leakage of powered blocks) |
| `Retention power (production)` | power-state-spec | Retention state (retained SRAM, always-on logic, DRAM self-refresh) |
| `SRAM capacity (<scope>)` | power-state-spec, interface-spec, target-spec-sheet | Retained memory size, on-chip memory rows |
| Transition latency: `<State> entry latency (<scope>)` and `<State> exit latency (<scope>)` | power-state-spec | Entry and exit latency of every non-active state |
| `DRAM bandwidth (production)` | interface-spec | Memory interface width and rate |

## Procedure

1. **Read the state and the SRS; start the file.** Run `npu-state show --json`. List every SRS row that states a total power, area, latency, cycle, energy, memory or bandwidth limit, with its scope (`[Pilot]`, `[Prod]` or `[Both]` in the Title). Start from `${CLAUDE_SKILL_DIR}/templates/ppa-budget.md`; fill the control table (Document `{{DOC_PREFIX}}-PR-PPA-BUDGET` with the prefix recorded in the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `chief-architect`) and the first `## Revision history` row. Raise the minor version with a revision row for each review round; the gate skill sets `Approved` and the next major version at G2.
2. **Decide which trees exist.** Pilot trees only when `pilot` is not `none` (for an `fpga` pilot, budget FPGA resources such as LUTs and block RAM instead of area). Production trees are optional when `business_model` is IP licensing of a configurable design or when there is no production target; for configurable IP, budget the reference configuration and say so in an assumption.
3. **Pick additive metrics.** A budget tree only works when children add up to the parent. Use:
   - power (mW), idle power and retention power per state, and energy per token or per inference (mJ/token);
   - area (µm² for the pilot, mm² for production) and logic size (kGE);
   - latency or cycles of **serial** stages (for example TTFT = host transfer + prefill + first decode step);
   - memory capacity (MB, KiB) and a bandwidth share of one memory interface (GB/s).

   Convert throughput targets before budgeting: a tokens/s target becomes a time-per-token budget (1 ÷ target), a tokens/J target becomes an energy-per-token budget (1 ÷ target). Do not budget TOPS, TOPS/W or tokens/s directly; they do not add.
4. **Write the roots.** One root per metric and scope, with `Parent` `—`, the number from the SRS row and that row's ID in `Req`. Tags are file-local: cite the REQ ID in `Req` and re-list the number's source or assumption in this file's `## Sources` or `## Assumptions`. A metric with no SRS row behind it is a gap: add the requirement first (`system-requirements-spec`).
5. **Decompose into blocks.** Use the same block structure for both scopes, at small scale for the pilot (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, pilot target: "the same blocks at small scale"):
   - **Pilot:** MAC array, softmax/norm/GELU units, on-tile memory (on sky130 usually latches or flip-flops; an SRAM macro where the shuttle offers one that fits), control and DMA, host interface (SPI).
   - **Production:** NPU cluster (MAC arrays, nonlinear engines, DMA and scheduler), shared SRAM, LPDDR controller and PHY, PCIe controller and PHY, control core and always-on logic, IO ring.
   - Give the idle-power and retention-power trees the blocks that stay powered in those states, and split the SRAM-capacity tree by what it holds (resident weights, retained buffer, KV-cache window, activations), so power-state-spec and interface-spec can read their numbers instead of inventing them.
   - **Transition latency:** one tree per entry and per exit of every non-active state (metric `<State> entry latency (<scope>)` or `<State> exit latency (<scope>)`, unit µs or cycles). The children are the serial steps along that entry or wake path (drain, save, gate, link-state change; power ramp, boot ROM, firmware verify, weight reload, restore), which add up to the latency; a one-step transition is a one-row tree. power-state-spec copies the roots into its Entry and Exit latency columns.

   Go one or two levels deep in S3; S4 and S5 refine the leaves.
6. **Anchor every area and memory leaf in PDK data.** Read `${CLAUDE_SKILL_DIR}/references/pdk-anchors.md` and copy the anchors for the project's `pdk` into `## 4. Technology anchors`, re-listing each original source with its access date under this file's `## Sources`:
   - **standard-cell density:** NAND2 area of the named cell library, and the utilisation you plan with; logic area = kGE × 1000 × NAND2 area ÷ utilisation;
   - **SRAM macros:** the actual macro sizes the design will use (not the best µm² per bit), plus a halo allowance;
   - **IO cells:** pad width (the pitch when pads abut), pad height and corner size;
   - then estimate the die with the reference's method: core-limited edge versus pad-limited edge, take the larger, and say which limit decided it. Check the anchors existed at the concept date (`as_of`); if the PDK added a macro later, use what existed then.

   **PDK other or none.** For a 16/12 nm or 5/4 nm class commercial node, start from section 8 of `pdk-anchors.md` (public logic-density and SRAM-bitcell anchors, all Low confidence). For any PDK or node not in the reference, research the same three anchors for that node as of `as_of`, cite them with dates and give the leaves Medium or Low confidence; never reuse open-PDK numbers for another node. For no PDK (process-agnostic soft IP), budget logic in kGE and memory in KiB, and give area only at a named reference node with its source. Where no anchor can be found, say so in an assumption, give the leaf Low confidence and open a `RISK-`; never let an unsourced density cut a memory or the die below what the requirements need.
7. **Fit the pilot into its tiles** (shuttle pilots; phase1-update-1 §7). Read the state's `tile` and section 5 of `pdk-anchors.md`, the one source of tile geometry (Sky130 tile about 167 × 108 µm, shapes `1x1` to `8x2`, exact digital block outlines; IHP about 202 × 155 µm and GF180 about 340 × 160 µm, with their own shapes; confirm for the chosen shuttle). For a multi-tile project, the area is the block outline (Sky130 2x2: 334.88 × 225.76 µm), not W × H single tiles.
   - **fixed** (`tiles` such as `2x2`, or `area_mm2`): the `Area (pilot)` root's Budget is the fixed outline in µm², tagged with its source, and the tile-fit note states `<w> × <h> µm = <area> µm²`. `budget_valid` then fails at G2 whenever the leaves plus the root margin exceed the booked tiles. If the estimate does not fit, compute the gap and propose ranked options with estimated savings: scale the array or datapath, cut on-tile memory (registers or external memory), lower precision, bit-serial or time-multiplexed compute, move blocks to an FPGA companion, split across tiles or slots, or pilot only the critical block. Record the user's choice as an ADR (`decision-record`) and update the SRS rows it changes.
   - **estimate**: sum the leaves, divide by the planned utilisation, and suggest the smallest tile configuration whose outline covers it, plus the number of shuttle `slots` when one project is not enough. Record the suggestion in an assumption and an ADR, and set the root to that outline so the fit is checked from then on.
8. **Set the margins.** Put a margin on every parent and record why as an `[A#]` assumption: larger where the estimate has no silicon or synthesis data behind it, smaller where a number comes from a PDK or shuttle document. Pilot area margins must also cover routing and placement density. Margins are a chief-architect decision; this skill gives no default percentage.
9. **Estimate the leaves.** Each leaf number gets a tag: `[S#]` when it comes from a cited document or an anchor, `[A#]` when it is an estimate, with the method and confidence (Low, Medium, High) written in the assumption.
10. **Write the tables.** Copy the template, keep its headers exactly, replace every row and anchor marked `EXAMPLE` and delete the marker, and keep one table per metric under `## 2. Pilot tile budgets` and `## 3. Production budgets`.
11. **Run the checker** (see Quality checks). For each `[rollup]` error, re-allocate between siblings or revisit the estimate. Do not shrink a margin to make a tree close without writing down why. If the tree cannot close, the requirement is infeasible: raise a `RISK-` entry (`risk-register`), record the trade-off in an ADR (`decision-record`) and change the SRS row before G2.
12. **Paste the summary.** Put the checker's text output in section 5 so reviewers see headroom per parent.
13. **Hand off.** power-state-spec and interface-spec read the trees listed under Outputs; target-spec-sheet repeats the roots. S4 (`/soc:arch`) uses the leaves as KPIs. After G2 passes, `docs/product-research/**` is frozen; a budget change then needs a user-approved ECO (`npu-state eco open --path docs/product-research/requirements/ppa-budget.md --reason "<why>"`) before `npu-guard` allows the edit, a `## Revision history` row naming the ECO, and `npu-state eco close ECO-NNN` when done.

## Quality checks

```bash
npu-trace evidence docs/product-research/requirements/ppa-budget.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
python3 "${CLAUDE_SKILL_DIR}/scripts/budget_rollup.py" docs/product-research/requirements/ppa-budget.md --srs docs/product-research/requirements/srs.md
python3 "${CLAUDE_SKILL_DIR}/scripts/budget_rollup.py" docs/product-research/requirements/ppa-budget.md --strict --json
npu-trace validate docs/product-research/requirements/ppa-budget.md
npu-trace matrix --write
npu-gate check G2
```

- The checker exits 0 (no errors), 1 (errors) or 2 (file missing, bad option). `--strict` turns warnings into errors; use it before the gate.
- Checker rules: `rollup` (children sum > budget − margin), `margin` (not a number, over 100%, larger than the budget), `duplicate`, `parent`, `root` (none or more than one per metric), `unit`, `cycle`, `req` (missing, malformed, or with `--srs` not in the SRS), `number` (a Budget cell that is not one plain number), `cell`, `width`, `placeholder`; warnings `tag` (untagged number) and `metric` (name not `<Quantity> (pilot|production)`).
- `npu-gate check G2` runs `budget_valid`: Budget numbers, duplicate blocks, parents, units, cycles and the sum rule (children ≤ parent − margin). It does not check evidence tags, one root per metric, margin limits or Req IDs against the SRS, so run the checker as well.
- Every root's number equals the number in its SRS row; every anchor carries a source and a date.
- With `tile` fixed, the `Area (pilot)` root equals the booked outline, so `budget_valid` proves the tile fit.
- G2's `docs_versioned` check passes: control table after the H1 and a revision row for the current Version.
- No template sample is left behind: the placeholder check flags any text still carrying the template's `EXAMPLE` marker or `{{DOC_PREFIX}}`, and `npu-gate check G2` fails on it.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **Budgeting non-additive metrics.** TOPS, TOPS/W and tokens/s do not sum over blocks; convert to time, cycles or energy per token first.
- **Summing overlapped stages.** Weight streaming overlaps compute during decode; adding them double-counts. Budget the serial critical path, or budget bandwidth and compute in separate trees.
- **Hidden margin stacking.** A margin on every level compounds. Keep each margin visible in the `Margin` column and explain it once in the assumptions.
- **Mixed units or unit words in cells.** `mW` and `W` in one tree is an error. A Budget cell holds a plain number with its evidence tags, such as `20 [A4]` or `1,200 [S2]`, which `budget_valid` reads after stripping the tags; a unit word in the cell (`20 mW`) is not a number to it, so the unit goes in the `Unit` column.
- **Only active power.** Without idle and retention trees, power-state-spec has to guess its state powers and the average over a duty cycle is unsupported.
- **Unanchored densities.** A guessed SRAM, logic or pad density mis-sizes the die and shrinks memory below what the workloads need; SRAM density alone differs by about four times between the open PDKs (`references/pdk-anchors.md`). Take the anchors from the PDK files as of the concept date.
- **Forced trees.** A production tree for configurable IP with no production target, or a pilot tree when `pilot` is `none`, adds numbers nobody owns.
- **A pilot root that is not the tile outline.** With `tile` fixed, any other root (a hoped-for area, four tiles ignoring their arrangement) lets a design that cannot fit pass `budget_valid`. Use the outline the shuttle states for the booked shape.
- **Peak versus typical.** Say in the assumption whether a power number is peak or typical, at which corner, voltage and clock.
- **Editing after the freeze.** After G2 the file is frozen; open an ECO first (`npu-state eco open`).

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md` §2, §4 (Budget table), §6 (G2 `budget_valid`), §8 (owners).
- Plan: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, "Target chip envelope" (pilot target; production envelope) and the S3 row of "Stage-by-stage plan"; amendment `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md` §2 (state `pdk`, `tile`), §4 (versioning), §7 (tile size and fit).
- Tiny Tapeout Sky130 template (`info.yaml`, single tile about 167 × 108 µm; valid tile shapes `1x1` to `8x2`): https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml ; IHP template (about 202 × 155 µm): https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- Tiny Tapeout memory specification (latch and flip-flop capacity per Sky130 tile, RAM32 macro, IHP SG13G2 SRAM macro areas): https://tinytapeout.com/specs/memory/ ; block outlines for every PDK (Sky130 2x2: 334.88 × 225.76 µm): https://github.com/TinyTapeout/tt-support-tools/tree/main/tech ; GF180 template (about 340 × 160 µm): https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- SkyWater SKY130 PDK (default; sky130_fd_sc_hd at 1.8 V): https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html ; IHP Open PDK (SG13G2: 0.13 µm BiCMOS, 1.2 V thin-oxide logic): https://github.com/IHP-GmbH/IHP-Open-PDK
- Decode is bandwidth-bound (tokens/s ≈ bandwidth ÷ bytes read per token): `${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`.
