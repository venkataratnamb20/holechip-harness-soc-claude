# CN-4K performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-PERFORMANCE-MODEL | 0.4 | Draft | 2026-12-17 | performance-modeler |

**Inputs:** `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml`, `perf/peak/*.toml`, `perf/pilot/*.toml`, CLIENTNPUIP-AP-DESIGN-SPACE, CLIENTNPUIP-PR-SRS and CLIENTNPUIP-PR-TARGET-SPEC-SHEET (frozen).

## 1. Operating points

- Selected design point: DP-01 (CLIENTNPUIP-AP-DESIGN-SPACE; CAND-01 in CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; ADR-0005, ADR-0006): 4096 MACs at the 1.25 GHz of SPEC-070, 2048 KiB of SRAM, 64 GB/s of system memory (RUN-08a454b4ed). The KPIs are judged at the specified operating point: no margin comes from a clock above the spec.
- Peak-activity evaluation: KPI-09 (REQ-PWR-001, power "at peak INT8 throughput on WL-11") is evaluated on `perf/peak/arch.toml`, DP-01 with every array engine at utilisation 1.0 (RUN-ff56ea4679); every other production KPI uses the mapped utilisations of `perf/arch.toml` (RUN-88287e66a5).
- Pilot design point: DP-51, the Sky130 4x4 slice marked `Pilot` in CLIENTNPUIP-AP-DESIGN-SPACE, evaluated with `perf/pilot/` (RUN-694b72f96f); all four of its rows are in the table, KPI-52 included.
- Model: the analytical engine of `npu-perf` (engine `builtin`, the engine version RUN-88287e66a5 records): each operator timed on its own engine (array, 16-bit attention passes, batch-1 matrix-vector work, convolutions, non-GEMM unit) at its own roof, phase times summed.
- Margin is the headroom against the target in percent. G3 asks for at least the gate's `kpi_margin_pct` on every row, except an exact target (`= X`), which passes with zero margin when the model meets it.
- Targets are the SRS acceptance criteria [S1]: REQ-PERF-007's real-time factor of 0.2 on a 10 ms hop is a latency of at most 2 ms per hop (KPI-07) [A1]. REQ-PERF-001 defines its own value, 4096 MACs × 2 × 1.25 GHz = 10.24 TOPS [S1][S2]: at the specified operating point the peak is fixed, so KPI-01 is the exact target `= 10.24`, which fails if the model is above or below it, not only below.
- Planes: REQ-PWR-001, REQ-PWR-002 and REQ-PWR-006 are written at the NPU or core rail [S1], so KPI-09, KPI-10 and KPI-53 are `core` KPIs and no regulator efficiency applies.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Peak INT8 throughput, one core | REQ-PERF-001 | — | — | = 10.24 | 10.24 | TOPS | 0 | Pass | RUN-88287e66a5 |
| KPI-03 | Assistant decode rate, WL-01 | REQ-PERF-003 | WL-01 | decode | >= 12 | 31.78 | tokens/s | 164.9 | Pass | RUN-88287e66a5 |
| KPI-04 | Short-prompt first token, WL-02 | REQ-PERF-004 | WL-02 | prefill | <= 500 | 111.8 | ms | 77.64 | Pass | RUN-88287e66a5 |
| KPI-05 | Document-prompt first token, WL-03 | REQ-PERF-005 | WL-03 | prefill | <= 3000 | 799.7 | ms | 73.34 | Pass | RUN-88287e66a5 |
| KPI-06 | Camera effect frame rate, WL-06 | REQ-PERF-006 | WL-06 | single | >= 30 | 1280 | frames/s | 4167 | Pass | RUN-88287e66a5 |
| KPI-07 | Voice focus latency per 10 ms hop (real-time factor 0.2), WL-08 | REQ-PERF-007 | WL-08 | single | <= 2 | 0.03612 | ms | 98.19 | Pass | RUN-88287e66a5 |
| KPI-08 | ResNet-50 Offline throughput, WL-11 | REQ-PERF-009 | WL-11 | single | >= 600 | 988.9 | inferences/s | 64.82 | Pass | RUN-88287e66a5 |
| KPI-09 | Peak active power on WL-11 at full array activity | REQ-PWR-001 | WL-11 | single | <= 1.5 | 1.195 | W | 20.35 | Pass | RUN-ff56ea4679 |
| KPI-10 | Camera effect energy per frame at the NPU rail, WL-07 | REQ-PWR-002 | WL-07 | single | <= 1 | 0.0618 | mJ/frame | 93.82 | Pass | RUN-88287e66a5 |
| KPI-11 | Core die area with 2048 KiB SRAM (cells at 70% placement, macros with halo) | REQ-AREA-001 | — | — | <= 1.5 | 1.239 | mm2 die | 17.39 | Pass | RUN-88287e66a5 |
| KPI-51 | Pilot MAC rate, 16 MACs at 50 MHz | REQ-PERF-012 | — | — | = 0.0016 | 0.0016 | TOPS | 0 | Pass | RUN-694b72f96f |
| KPI-52 | Pilot cell area within the 4x2 tile at 60% density | REQ-AREA-002 | — | — | <= 0.086573 | 0.07438 | mm2 | 14.09 | Pass | RUN-694b72f96f |
| KPI-53 | Pilot power on the WL-13 prompt at the 1.8 V core supply | REQ-PWR-006 | WL-13 | prefill | <= 0.01 | 0.006476 | W | 35.24 | Pass | RUN-694b72f96f |
| KPI-54 | Pilot WL-13 prompt pass (16 tokens) | REQ-PERF-013 | WL-13 | prefill | <= 1 | 0.1506 | ms | 84.94 | Pass | RUN-694b72f96f |

## 3. Margins and risks

- **Peak (KPI-01)** meets REQ-PERF-001 exactly: 10.24 TOPS at 1.25 GHz (RUN-88287e66a5). The former 12% "margin" came from a 1.4 GHz design clock above SPEC-070; it is gone, and it was not a margin the specification could use (CLIENTNPUIP-AP-DESIGN-SPACE, DP-02).
- **Power at peak (KPI-09)** is 1.195 W at full array activity, 20.35% under 1.5 W (RUN-ff56ea4679). It is the energy constant's KPI: it fails above about 0.14 pJ per operation, and the pessimistic 0.16 pJ gives 1.775 W (RUN-29f1215f32). RISK-021.
- **ResNet-50 (KPI-08, Should)** is 988.9 inferences/s, 64.82% over 600 (RUN-88287e66a5), from the mapped convolution utilisation (0.79). It needs 0.479 [S3]: the pessimistic corner passes at 613.4 and the utilisation shipping client NPUs measure in SingleStream fails at 300.4 (RUN-9a73fdb595, RUN-7f9fd6d777). RISK-017.
- **Die area (KPI-11)** is 1.239 mm², 17.39% under 1.5 mm² (RUN-88287e66a5), from sourced densities and a gate-level breakdown, not from the budget's leaves; the pessimistic densities give 1.417 mm² (RUN-9a73fdb595). The FP16 mode costs about 0.19 mm² of it (CLIENTNPUIP-AP-DESIGN-SPACE). RISK-015.
- **Decode (KPI-03)** is 31.78 tokens/s, 164.9% over 12 (RUN-88287e66a5), memory-bound at 64 GB/s with the batch-1 weight-load ceiling at twice the memory roof (CLIENTNPUIP-AP-ROOFLINE). On a 34 GB/s licensee system it is 16.89 tokens/s (DP-06, RUN-08a454b4ed), 40.8% above 12 [A2]. RISK-016.
- **First tokens (KPI-04, KPI-05)** run W4A16 at the INT8 MAC rate, the rate ADR-0003 and ADR-0006 fix and CLIENTNPUIP-AP-ARCHITECTURE-SPEC states; attention runs at a quarter rate in four byte passes and the LM head as matrix-vector work, both in the 111.8 and 799.7 ms (RUN-88287e66a5).
- **Pilot area (KPI-52)** is 14.09% under the 4x2 tile's usable cell area after ADR-0007's shared multiplier (RUN-694b72f96f); it was 7.2% before, below the gate margin and omitted from the previous table (CLIENTNPUIP-AP-DESIGN-SPACE).

## 4. Requirements covered elsewhere

- REQ-PERF-011 (Must, Analysis: four cores, 40.96 TOPS, one driver and compiler build) is a configuration, not a per-core rate: the old KPI-02 (one core's peak with a target of a quarter of 40.96) measured nothing new and is retired. The four-core configuration is DP-07 (40.96 TOPS at the specified clock, RUN-08a454b4ed); the cross-core event commands EVT.SIGNAL and EVT.WAIT of CLIENTNPUIP-AP-ISA carry the requirement at G3, and an `analysis` VP row closes it at G4 (ADR-0008).
- REQ-PERF-002 (Should: INT4 weights at twice the INT8 rate) and REQ-NUM-004 (Should: FP16 at half the rate) are rates of the main engine (W4A8 4 and FP16 1 operations per MAC per cycle, `perf/arch.toml`) and Numerics rows with golden functions (CLIENTNPUIP-AP-NUMERICS); no workload of the model runs W4A8 or FP16, so no KPI measures them.
- REQ-PERF-008 (Should, WL-09) and REQ-PERF-010 (Could, WL-05) have no KPI: their workloads are not modelled yet (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS, Not modelled).
- REQ-PERF-012 (pilot MAC rate) is KPI-51, an exact target; REQ-PERF-013 (pilot forward pass) is KPI-54.

## 5. Model limits

- First-order: each operator at its own roof, no overlap between operators or engines, no host or driver overhead. The array utilisations come from an array-cycle mapping (RUN-b3fbeb82e3) times a system factor of 0.8 for the losses it does not see (CLIENTNPUIP-AP-DESIGN-SPACE, A8). A cycle-level cross-check (SCALE-Sim or LLMCompass) replaces the factor before S6; neither tool is installed in this environment and installing one needs the user's approval [S3].
- One energy per operation per engine; no voltage or temperature scaling. Static power is the PPA budget's leaf.
- The pilot model streams weights and the KV cache through the 8-bit IO but not the activations, which the tile also streams. They add at most about 4 KB per WL-13 prompt pass, about 0.08 ms at 50 MB/s [A3]: the prompt pass would take about 0.23 ms against KPI-54's 1 ms.
- The whole WL-13 forward pass is the prompt pass plus four decode steps of 0.0736 ms (RUN-1f1006e717): 0.445 ms, about 22,250 cycles at 50 MHz against the 50,000 of REQ-PERF-013 [A4].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): acceptance criteria of REQ-PERF-001 (4096 MACs × 2 × 1.25 GHz), -003, -004, -005, -006, -007 (real-time factor 0.2), -009, -011, -012, -013, REQ-PWR-001 (NPU core at peak INT8 throughput on WL-11), -002 (NPU rail), -006 (1.8 V core supply), REQ-AREA-001, -002, REQ-CLK-001.
- [S2] Project file `docs/product-research/requirements/target-spec-sheet.md` (CLIENTNPUIP-PR-TARGET-SPEC-SHEET): SPEC-004 4096 MACs per cycle and SPEC-070 1.25 GHz.
- [S3] H. Zhang et al., "LLMCompass: enabling efficient hardware design for large language model inference", ISCA 2024, https://github.com/PrincetonUniversity/LLMCompass; R. Raj et al., SCALE-Sim v3, https://github.com/scalesim-project/scale-sim-v3; and CLIENTNPUIP-AP-DESIGN-SPACE, assumption A19: 600 × 8.18 GOP = 4.908 TOPS is 0.479 of 10.24 TOPS.

## Assumptions

- [A1] Real-time factor = processing time ÷ audio duration (CLIENTNPUIP-PR-WORKLOAD-CATALOGUE metric definition); 0.2 × 10 ms = 2 ms per hop.
- [A2] 16.89 ÷ 12 − 1 ≈ 40.8%, from DP-06's modelled decode rate (RUN-08a454b4ed).
- [A3] WL-13 activations: 16 tokens × 16 values in and out of each of its GEMMs, its attention scores and its FFN width of 64, at most about 4 KB of bytes over the stream; 4 KB ÷ 50 MB/s ≈ 0.08 ms; 0.1506 + 0.08 ≈ 0.23 ms (RUN-694b72f96f).
- [A4] 0.1506 + 4 × 0.0736 = 0.445 ms (RUN-694b72f96f, RUN-1f1006e717) × 50 MHz ≈ 22,250 cycles.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-01 and the pilot KPIs at DP-51 in prose |
| 0.2 | 2026-12-16 | performance-modeler | Pilot KPIs KPI-51, KPI-53 and KPI-54 join the KPI table at the `Pilot` point DP-51 |
| 0.3 | 2026-12-17 | performance-modeler | Rework after the independent review: KPIs at the specified 1.25 GHz with engine version 3 (RUN-88287e66a5); KPI-01 exact; KPI-02 retired (REQ-PERF-011 carried by ISA rows, DP-07 and an analysis VP row); KPI-09 at full activity (RUN-ff56ea4679); KPI-10 and KPI-53 with plane `core`; KPI-11 in die area; KPI-52 back in the table at 14.09% (RUN-694b72f96f, ADR-0007) |
| 0.4 | 2026-12-17 | performance-modeler | Re-recorded mapping import RUN-8584d6d199 as RUN-b3fbeb82e3 after formatting the mapping script `perf/mapping/ws_map.py` (ruff format, no code change; `ws-util.csv` unchanged); results unchanged |
