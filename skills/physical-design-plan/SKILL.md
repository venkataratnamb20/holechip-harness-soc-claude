---
name: physical-design-plan
description: Use when S5 plans the physical design before RTL - die or tile area, utilisation, clock target, macros, power grid and the open flow - and checks the block budget fits the die or the shuttle tile, or when docs/architecture-and-plan/micro-architecture/pd-plan.md is created, edited or reviewed.
when_to_use: Trigger phrases include "physical design plan", "floorplan plan", "die area", "utilisation", "does it fit the tile", "macro placement plan", "power grid plan", "LibreLane".
paths:
  - docs/architecture-and-plan/micro-architecture/pd-plan.md
---

# Physical-design plan (S5)

## Purpose

Check, before RTL, that the design can be laid out: the die (or shuttle tile) area at a realistic utilisation holds the block budget, the clock target matches the design point, and macros, power grid and flow are chosen. The block budget's area leaves are cell area (standard cells plus hard-macro outlines), so the utilisation is applied here, once. S10 executes the plan with LibreLane or OpenROAD-flow-scripts. G4's `pd_plan_valid` checks the required items and the area fit: `Die area × Utilisation / 100 ≥` the sum of the block-budget area leaves, and with a fixed tile the die area is no larger than the tile's.

The `physical-design-engineer` writes the file; the `rtl-designer` and `chief-architect` review it.

**Other SoCs:** the same items apply to any digital die; a design with analog blocks adds their area and keep-out zones, and a full die adds the pad ring and seal ring (LibreLane's full-chip flow).

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk`, `shuttle` and `tile` (`fixed` with `tiles` or `area_mm2`, or `estimate`).
- `docs/architecture-and-plan/micro-architecture/block-budget.md`: the area leaves to place.
- `docs/architecture-and-plan/micro-architecture/clock-reset.md` and `microarch-spec.md`: clocks and memories (macros or standard-cell memory).
- `docs/architecture-and-plan/architecture/design-space.md` (frozen at G3): the clock and area of the selected (`Yes`) design point and of the pilot's (`Pilot`) point.
- `${CLAUDE_SKILL_DIR}/templates/pd-plan.md`: template.

## Outputs

`docs/architecture-and-plan/micro-architecture/pd-plan.md` (Document `{{DOC_PREFIX}}-AP-PD-PLAN`, Owner `physical-design-engineer`) with `## 1. Plan`, `## 2. Area fit`, `## Sources`, `## Assumptions` and `## Revision history`.

PD table (exact header, phase2-contract §4.2):

```text
| Item | Value | Unit | Basis |
```

| Column | Rule |
| --- | --- |
| `Item` | Required: `Die area` (Unit `mm2`), `Utilisation` (Unit `%`), `Clock` (Unit `MHz`), listed first, each in exactly one row named exactly so (case and spacing aside); add tile, macros, power grid, flow, IO under other names |
| `Value` | A number or a short text |
| `Unit` | The unit, or `—` for text |
| `Basis` | An evidence tag, or an `ADR-`, `RUN-` or `DP-` ID |

## Procedure

1. **Read the state.** Copy `${CLAUDE_SKILL_DIR}/templates/pd-plan.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-PD-PLAN`, Version `0.1`, Status `Draft`, Owner `physical-design-engineer`).
2. **Choose the die the required rows describe.** With a shuttle pilot, the `Die area`, `Utilisation` and `Clock` rows are the pilot die's: G4 compares them with the `Area (pilot)` leaves of the block budget, and the clock is the `Pilot` design point's. Without one they are the production die's and its `Area (production)` leaves. Put these three rows first in the table. The gate reads the row whose Item is exactly `Die area`, `Utilisation` (or `Utilization`) or `Clock`, case and spacing aside, and fails when two rows name the same item; `Die area (pilot)` or `Core clock` are other items. With a shuttle pilot and `Area (production)` block budgets, add the production die as `Die area (production)` (mm2) and `Utilisation (production)` (%) rows: G4 fits the `Area (production)` leaves in them, and checks that the production die (these rows, or the required rows without a shuttle) does not exceed the S3 `Area (production)` budget root. Show both fits in `## 2. Area fit` with their arithmetic, tagged.
3. **Set the die area**: with a fixed tile, the tile's outline from the shuttle's tile sizes (`npu-state show --json` gives the tile; the Sky130 2x2 block is 334.88 × 225.76 µm per the shuttle tools); with an area, that area; in estimate mode, the block-budget total divided by the planned utilisation, rounded up to the smallest tile that fits.
4. **Choose the utilisation**: lower for small, routing-limited tiles and for designs with wide buses; state the basis.
5. **Check the fit**: `Die area × Utilisation / 100` against the sum of the block budget's area leaves of that die (convert µm² to mm²: divide by 1e6). If it does not fit, reduce the design through the architect (smaller array, less memory) or request a larger tile; record the choice in an ADR. On an open-shuttle pilot the leaves must already stand on the Pilot cell-count table of `block-budget.md` (G4 `block_budget_valid` puts a floor under each from the flops, gates and macros it counts) and must include the scan allowance of `dft-plan.md`: a fit against leaves nobody counted proves nothing.
6. **Plan macros, power grid and IO**: SRAM macros if the PDK has them, else standard-cell memory; the shuttle's power straps or a custom grid; pins from `interfaces.md`.
7. **Name the flow**: LibreLane (the shuttle's GitHub Actions for Tiny Tapeout) or OpenROAD-flow-scripts, with the PDK.
8. **Run the Quality checks.**

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/pd-plan.md
npu-trace evidence docs/architecture-and-plan/micro-architecture/pd-plan.md
npu-gate check G4
```

- `Die area`, `Utilisation` and `Clock` rows exist with the right units; the area fit holds (G4 `pd_plan_valid`).
- With a fixed tile, the die area is no larger than the tile's outline.
- Every row has a basis; G4's `docs_versioned` passes.

## Pitfalls

- **100% utilisation**: placement and routing need free space; small tiles route worse than large dies.
- **Mixing µm² and mm²** between the block budget and this plan.
- **Applying the utilisation twice**: block-budget leaves are cell area; a leaf that already includes whitespace makes the fit look worse than it is.
- **A production row unmarked or reworded**: with a shuttle pilot the gate reads the production die only from rows named exactly `Die area (production)` and `Utilisation (production)`; `Production die area` is not one of them, and a second `Die area` row fails as ambiguous.
- **Cell area for die area**: the block budget's leaves and the model's `area_mm2` are cell area; the die is cell area over utilisation, and only the die is compared with the S3 die-area budget.
- **Forgetting the tile channels**: a multi-tile Tiny Tapeout block includes the channels between tiles; use the shuttle's outline, not tiles × tile size.
- **Clock above the design point** without a timing basis.
- **A pilot that fits only top-down.** Leaves split from the tile area always sum to the tile; state memory built from flops (a 256-byte buffer is 2,048 flops, about 41,000 µm² of sky130 cell area before any logic) is what overflows it. Check the fit after the cell counts are in, and again after the DFT allowance.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2 (PD table), §6 (G4 `pd_plan_valid`).
- LibreLane documentation: https://librelane.readthedocs.io/en/latest/
- OpenROAD floorplanning (`ifp`) and power grid (`pdn`): https://openroad.readthedocs.io/en/latest/main/src/ifp/README.html
- Tiny Tapeout Sky130 block outlines: https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/sky130A/tile_sizes.yaml
