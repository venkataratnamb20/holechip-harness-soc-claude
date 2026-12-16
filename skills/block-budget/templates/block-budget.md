# Block budget: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-BLOCK-BUDGET | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout Sky130 shuttle
**Inputs:** `docs/product-research/requirements/ppa-budget.md` (roots, frozen at G2), `docs/architecture-and-plan/architecture/architecture-spec.md` (blocks, frozen at G3)

> Template from the `block-budget` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. Each root row repeats a row of the S3 PPA budget (same Block and Metric, a budget no larger); the children are the architecture's `BLK-` blocks. Area budgets are cell area (synthesised standard cells plus hard-macro outlines), not placed area: the PD plan divides their sum by its utilisation. Blocks the pilot does not build go in an `Area (production)` tree, never in a zero-area pilot row. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Pilot tile | Area (pilot) | 75602.5 [S1] | µm² | 30% [A1] | — | REQ-AREA-002 |
| EXAMPLE: BLK-sram | Area (pilot) | 18036 [S2] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002, REQ-MEM-003 |
| EXAMPLE: BLK-mac-array | Area (pilot) | 15000 [A2] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002 |
| EXAMPLE: BLK-nonlinear | Area (pilot) | 8000 [A2] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002 |
| EXAMPLE: BLK-ctrl | Area (pilot) | 3000 [A2] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002 |
| EXAMPLE: BLK-host-if | Area (pilot) | 2000 [A2] | µm² | 0 | EXAMPLE: Pilot tile | REQ-AREA-002, REQ-IF-002 |

Roll-up: 18036 + 15000 + 8000 + 3000 + 2000 = 46036 µm² [A2] ≤ 75602.5 × (1 − 0.30) = 52921.75 µm² [S1] [A1].

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Pilot tile | Power (pilot) | 20 [A3] | mW | 10% [A1] | — | REQ-PWR-002 |
| EXAMPLE: BLK-mac-array | Power (pilot) | 9 [A3] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: BLK-nonlinear | Power (pilot) | 3 [A3] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: BLK-sram | Power (pilot) | 2 [A3] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: BLK-ctrl | Power (pilot) | 2 [A3] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |
| EXAMPLE: BLK-host-if | Power (pilot) | 1 [A3] | mW | 0 | EXAMPLE: Pilot tile | REQ-PWR-002 |

Roll-up: 9 + 3 + 2 + 2 + 1 = 17 mW [A3] ≤ 20 × (1 − 0.10) = 18 mW [A3] [A1].

## Sources

- [S1] Tiny Tapeout tt-support-tools, Sky130 block outlines (2x2: 334.88 × 225.76 µm), https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/sky130A/tile_sizes.yaml
- [S2] Tiny Tapeout memory specification (512 latch bits fill about one tile), https://tinytapeout.com/specs/memory/

## Assumptions

- [A1] EXAMPLE: Margins kept from the S3 PPA budget roots.
- [A2] EXAMPLE: Block areas from the S4 design-point area model, split by the micro-architecture; replaced by synthesis results in S6.
- [A3] EXAMPLE: Block power at the pilot core clock and supply, typical corner, from the S4 power model.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | EXAMPLE: First block budget from the G2 roots and the G3 blocks |
