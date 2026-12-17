# NX-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-PERFORMANCE-MODEL | 0.1 | Draft | 2026-12-16 | performance-modeler |

> The KPIs the selected design point must meet, each traced to a `REQ-` row of the SRS, evaluated by `npu-perf kpi` from `perf/kpis.toml`. Every row and bullet marked EXAMPLE shows the format only: replace it with the project's own run and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. G3 needs every row at `Pass` with at least the gate's margin (`kpi_margin_pct` in the G3 gate definition); an exact target `= X` passes within 0.5 % and needs no margin. Rows of pilot-scope requirements cite the `kpi` run at the `Pilot` design point. List in section 3 the `Must` performance requirements covered by a Numerics or ISA row instead of a KPI.

## 1. Operating point

- Selected design point: EXAMPLE: DP-03 (`design-space.md`, CAND-03 in `architecture-selection.md`).
- Model: the analytical roofline model of `npu-perf` (engine `builtin`), with the technology constants and utilisation of `perf/arch.toml` (RUN-3c4d5e6f70).
- Margin is the headroom against the target, in percent: how far the model exceeds an at-least target, or stays under an at-most target, relative to the target.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | EXAMPLE: Decode throughput, WL-01 | REQ-PERF-001 | WL-01 | decode | >= 60 | 216.8 | tokens/s | 261.3 | Pass | RUN-3c4d5e6f70 |
| KPI-02 | EXAMPLE: Time to first token, WL-01 | REQ-PERF-002 | WL-01 | prefill | <= 250 | 37.83 | ms | 84.87 | Pass | RUN-3c4d5e6f70 |
| KPI-03 | EXAMPLE: Decode energy per token, WL-01 | REQ-PWR-001 | WL-01 | decode | <= 20 | 14.7 | mJ/token | 26.52 | Pass | RUN-3c4d5e6f70 |
| KPI-04 | EXAMPLE: Die area | REQ-AREA-001 | — | — | <= 25 | 22.38 | mm2 | 10.46 | Pass | RUN-3c4d5e6f70 |
| KPI-05 | EXAMPLE: Average power, WL-01 prefill | REQ-PWR-001 | WL-01 | prefill | <= 10 | 8.682 | W | 13.18 | Pass | RUN-3c4d5e6f70 |

## 3. Margins and risks

- EXAMPLE: Area (KPI-04) and prefill power (KPI-05) pass with the smallest margins, just above the gate's margin; they are the first to break if the fixed area grows with the wider memory interface. Track them in the risk register (RISK-007).
- EXAMPLE: Decode throughput (KPI-01) has a large margin in this model because it assumes the full DRAM bandwidth is usable [A1]; a measured LPDDR efficiency below that would cut it proportionally.

## 4. Model limits

- EXAMPLE: The model is first-order: no on-chip buffer conflicts, no DMA overlap losses, no host overhead. Before G4, cross-check the selected point with a cycle-level tool (SCALE-Sim, LLMCompass or ONNXim) and record its output with `npu-perf import` [S1].
- EXAMPLE: SRAM size changes only area here: the weights stream once per phase whatever the buffer, so the 8 MB buffer's benefit (KV-cache residency) is argued in the architecture spec, not modelled.
- EXAMPLE: Power is the average while a phase runs; the decode energy per token (KPI-03) is the figure to compare across points.

## Sources

- [S1] EXAMPLE: H. Zhang et al., "LLMCompass: enabling efficient hardware design for large language model inference", ISCA 2024, https://github.com/PrincetonUniversity/LLMCompass, accessed 2026-12-16.

## Assumptions

- [A1] EXAMPLE: The DRAM bandwidth in `perf/arch.toml` is the sustained bandwidth the NPU sees, after refresh and bus-turnaround losses; replace with the memory controller's measured efficiency.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: performance-modeler | EXAMPLE: First draft from the first KPI run |
