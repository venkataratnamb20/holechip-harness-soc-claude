# Physical-design plan: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-PD-PLAN | 0.1 | Draft | 2026-12-16 | physical-design-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout Sky130 shuttle
**Inputs:** `docs/architecture-and-plan/micro-architecture/block-budget.md`, `docs/architecture-and-plan/micro-architecture/clock-reset.md`, state `pdk` and `tile`

> Template from the `physical-design-plan` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly; `Die area`, `Utilisation` and `Clock` are required. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| EXAMPLE: Die area | 0.0756 | mm2 | [S1] |
| EXAMPLE: Utilisation | 65 | % | [A1] |
| EXAMPLE: Clock | 50 | MHz | [A2] |
| EXAMPLE: Tile | 2x2 | — | [A3] |
| EXAMPLE: Macros | none; the latch memory is built from standard cells | — | [S2] |
| EXAMPLE: Power grid | shuttle power straps; no extra rings | — | [S3] |
| EXAMPLE: Flow | LibreLane through the shuttle's GitHub Actions | — | [S3] |

## 2. Area fit

EXAMPLE: Placeable area 0.0756 × 65 / 100 = 0.0491 mm² [S1] [A1] holds the 0.0460 mm² [A4] of block leaves in `block-budget.md`, so the design fits the 2x2 tile [A3].

## Sources

- [S1] Tiny Tapeout tt-support-tools, Sky130 block outlines (2x2: 334.88 × 225.76 µm), https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/sky130A/tile_sizes.yaml
- [S2] Tiny Tapeout memory specification, https://tinytapeout.com/specs/memory/
- [S3] Tiny Tapeout Sky130 Verilog template and its GitHub Actions flow, https://github.com/TinyTapeout/ttsky-verilog-template

## Assumptions

- [A1] EXAMPLE: Placement utilisation that routes on a small digital tile; checked by the first S10 run.
- [A2] EXAMPLE: Core clock of the selected design point.
- [A3] EXAMPLE: Tile size fixed in the project state and the shuttle ADR.
- [A4] EXAMPLE: Sum of the Area (pilot) leaves of the block budget.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | EXAMPLE: First plan for the 2x2 tile |
