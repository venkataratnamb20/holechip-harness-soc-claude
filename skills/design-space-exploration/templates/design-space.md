# NX-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-DESIGN-SPACE | 0.1 | Draft | 2026-12-16 | performance-modeler |

> The design points compared for the architecture, from `perf/arch.toml` and the `sweep` run of `npu-perf sweep`. Every row and bullet marked EXAMPLE shows the format only: replace it with the project's own run and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. The candidates in `architecture-selection.md` map onto these points; the chief architect's choice is the single `Yes` row. A shuttle or FPGA pilot adds its point as the single `Pilot` row, citing the sweep run of its own file (`perf/arch-pilot.toml` when the pilot is on another node). Write the basis of every per-point override (utilisation, areas, energies, storage bits) in section 3.

## 1. Objective and constraints

- Objective: EXAMPLE: maximise `decode_tokens_per_s` on WL-01, because decode throughput is the first MRD need (REQ-PERF-001).
- Constraints: EXAMPLE: die area at most 25 mm² (REQ-AREA-001) and highest average power at most 10 W (REQ-PWR-001), both from the PPA budget roots.
- Technology constants (`[tech]` in `perf/arch.toml`): EXAMPLE: area per MAC [A1], SRAM area per KB [A2], energy per operation and per DRAM byte [A3], all for a 16 nm-class node until the node ADR names a foundry kit.

## 2. Design-point table

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 8192 | 1200 | 4096 | 68 | EXAMPLE: W4A8 | 19.66 | 14.19 | 4.842 | No | RUN-2b3c4d5e6f |
| DP-02 | weight-stationary | 16384 | 1200 | 8192 | 68 | EXAMPLE: W4A8 | 39.32 | 22.38 | 8.473 | No | RUN-2b3c4d5e6f |
| DP-03 | weight-stationary | 16384 | 1200 | 8192 | 136 | EXAMPLE: W4A8 | 39.32 | 22.38 | 9.385 | Yes | RUN-2b3c4d5e6f |

Power is the highest average power over the modelled workload phases; area is MACs and SRAM at the `[tech]` densities plus the fixed area. EXAMPLE: Power and energy are referred to the module's 3.3 V input: `regulator_efficiency = 0.85` for the buck converter at this load [A3], so they compare directly with the module-power requirement.

## 3. Comparison

- EXAMPLE: DP-02 doubles the array of DP-01 and halves the time to first token, but WL-01 decode does not move, because decode is memory-bound on both (see `roofline.md`, RUN-2b3c4d5e6f).
- EXAMPLE: DP-03 keeps the DP-02 array and doubles DRAM bandwidth; decode throughput doubles for no extra die area in this model, at the cost of a wider memory interface (more PHY area and pins, which the fixed area must absorb; check in the architecture spec).
- EXAMPLE: All three points are feasible under the constraints; DP-03 is the objective's best point and the chief architect's selection (CAND-03 in `architecture-selection.md`, ADR-0005).

## 4. Sensitivity

- EXAMPLE: Re-run the sweep with utilisation 0.5 and 0.85 [A4]; DP-03 stays the best decode point because decode does not depend on utilisation while it is memory-bound.

## Sources

- [S1] EXAMPLE: H. Kwon et al., "MAESTRO: a data-centric approach to understand reuse, performance, and hardware cost of DNN mappings", IEEE Micro 2020, https://arxiv.org/abs/1805.02566, accessed 2026-12-16 (dataflow cost trends behind the `[tech]` constants).

## Assumptions

- [A1] EXAMPLE: Area per MAC with its share of array wiring and registers; refine with a synthesis run of one PE in S5.
- [A2] EXAMPLE: SRAM area per KB including macro periphery, from the PDK's SRAM compiler data sheet once the node is chosen [S1].
- [A3] EXAMPLE: Energy per operation and per DRAM byte for the node class; replace with cited figures.
- [A4] EXAMPLE: Utilisation range used for the sensitivity check.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: performance-modeler | EXAMPLE: First draft from the first sweep run |
