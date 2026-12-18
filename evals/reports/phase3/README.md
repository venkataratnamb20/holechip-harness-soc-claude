# Phase 3 evaluation reports

Reports written while building and evaluating Phase 3 of the plugin (design: S6 to S8, gate G5).

## Independent review of G3 and G4 (2026-12-18)

Phase 3's stage commands need G4 recorded, and the five example projects had passed the G3 and G4 checks without either gate being recorded. Before recording them, a fresh-context gate reviewer scored both gates for each example in review mode, read-only, following `skills/gate-review`.

Every automated check passed (G3 19/19, G4 14/14 in all five). Every reviewer failed both gates on required human-judgement items, so **no gate was recorded**.

| Example | G3 | G4 | Report |
| --- | --- | --- | --- |
| adas-vision-soc | fail (H10, H18) | fail (H2, H3, H4, H7) | [adas-vision-soc-g3-g4.md](gate-review/adas-vision-soc-g3-g4.md) |
| client-npu-ip | fail (H1, H10, H11, H12) | fail (H2, H3, H5, H7) | [client-npu-ip-g3-g4.md](gate-review/client-npu-ip-g3-g4.md) |
| edge-llm-m2 | fail (H10) | fail (H2, H3) | [edge-llm-m2-g3-g4.md](gate-review/edge-llm-m2-g3-g4.md) |
| secure-iot-mcu | fail (H10, H12) | fail (H2, H3, H4, H5, H7) | [secure-iot-mcu-g3-g4.md](gate-review/secure-iot-mcu-g3-g4.md) |
| smart-camera-soc | fail (H10, H11, H12) | fail (H1, H2, H3, H4, H5) | [smart-camera-soc-g3-g4.md](gate-review/smart-camera-soc-g3-g4.md) |

Failures that recur:

- **Quantised accuracy is asserted, not shown** (G3-H10, all five): no cited or measured result for the product's own networks, or a cited result for a different quantisation scheme.
- **Datapath semantics missing from the golden model, the Numerics table and the ISA together**: bias, zero points and offsets, activation clamps, operands a golden function needs that its instruction does not carry.
- **Ports and registers that cannot be built** (G4-H2 and H3, all five): instructions with no path to their block, memories without address ports, missing interface pins, registers too narrow for the golden operands.
- **Reset, CDC and power-state gaps** against the documents' own rules (G4-H4, H5).
- **Verification plans that cannot verify the pilot** (G4-H7): no S6-stage row on a pilot block, or rows that test production-only properties.

The reports are the reviewers' output, saved word for word. The follow-up (harder G3 and G4 checks and authoring skills, rework of S4 and S5 in each example, re-review) is tracked in the changelog and in `docs/dev/`.
