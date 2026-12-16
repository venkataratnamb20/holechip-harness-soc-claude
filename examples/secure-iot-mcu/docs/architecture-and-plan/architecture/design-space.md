# SIM-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-DESIGN-SPACE | 0.1 | Draft | 2026-12-16 | performance-modeler |

The ML compute path of each candidate SoC organisation in `architecture-selection.md`, modelled as a design point by `npu-perf sweep` (RUN-92c7ddcbfb) from `perf/arch.toml` and `perf/model.toml`. For a microcontroller the axes are the engine organisation, its local buffer and the bandwidth of its weight path from NVM; the MAC count and clock are fixed by REQ-PERF-003 (16 MACs) and REQ-PERF-009 (64 MHz).

## 1. Objective and constraints

- Objective: minimise WL-04 latency (REQ-PERF-002), the one workload whose time depends on the design point, because it is bandwidth-bound (`workload-analysis.md`).
- Constraints: die area at most 4.5 mm², the 5.0 mm² root of REQ-AREA-002 less its 10 % margin [S1]; WL-01 latency at most 10 ms (REQ-PERF-001); WL-04 latency at most 5 ms (REQ-PERF-002).
- Technology: a 40 nm ultra-low-power production node (REQ-PROC-002) for which no foundry data exists yet (RISK-013); every constant is an estimate [A1] to [A7] with the S3 budget as its anchor [S1].

## 2. Design points

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 16 | 64 | 2 | 0.064 | INT8 | 0.002048 | 4.211 | 0.003666 | No | RUN-92c7ddcbfb |
| DP-02 | weight-stationary | 16 | 64 | 4 | 0.128 | INT8 | 0.002048 | 4.221 | 0.005084 | Yes | RUN-92c7ddcbfb |
| DP-03 | vector | 16 | 64 | 32 | 0.128 | INT8 | 0.002048 | 4.361 | 0.005084 | No | RUN-92c7ddcbfb |
| DP-04 | weight-stationary | 16 | 64 | 4 | 0.256 | INT8 | 0.002048 | 4.221 | 0.008668 | No | RUN-92c7ddcbfb |

"DRAM (GB/s)" is the weight path from the embedded NVM; "SRAM (KB)" is the engine's local buffer or tightly coupled memory, not the 128 KB application SRAM, which sits in the fixed area [A3]. Every point is feasible in RUN-92c7ddcbfb. The sweep's objective picks DP-04; the chief architect selects DP-02 (section 3 and ADR-0007).

## 3. Comparison

- **DP-01 (CAND-03, engine on the shared system bus).** Weights reach the engine over the shared 32-bit bus, modelled as half the dedicated port's rate [A3]; WL-04 takes 4.128 ms (RUN-92c7ddcbfb objective value), inside 5 ms with only 17 % headroom, and the bus is busy for the whole inference, so radio and CPU traffic would stretch it further.
- **DP-02 (CAND-01, command-driven engine with a dedicated 32-bit NVM weight port, ADR-0006).** WL-04 takes 2.064 ms (RUN-92c7ddcbfb); the port is the one REQ-MEM-003 already asks for. Selected.
- **DP-03 (CAND-02, vector unit in the application core with a 32 KB TCM).** Same modelled latency as DP-02, because the engine applies one utilisation to every point [A7]; it costs 0.14 mm² more for the TCM (4.361 against 4.221 mm², RUN-92c7ddcbfb) and keeps the application core awake for every MAC. Its real utilisation on DS-CNN layers is not modelled.
- **DP-04 (CAND-01 with a 64-bit NVM read port).** Halves WL-04 to 1.032 ms (RUN-92c7ddcbfb) and has the highest power, 8.668 mW, because the NVM energy is spent in half the time. The model does not price the wider NVM read path (sense amplifiers and bus width, [A3]); WL-04 already has 59 % margin at DP-02 (KPI-02), so the wider port buys margin the specification does not ask for. This is why the chief architect overrides the objective and selects DP-02.

## 4. Sensitivity

Rerunning the KPIs at DP-02 with pessimistic constants (utilisation 0.3, 6 pJ per operation, 50 pJ per NVM byte, 3 mW static) [A8]: WL-01 latency rises to 8.648 ms (13.5 % margin) and WL-01 energy to 0.05976 mJ (0.4 % margin), WL-04 energy to 0.02257 mJ (49.8 % margin). With twice the MAC area and a fixed area of 4.5 mm² the die is 4.533 mm² (9.3 % margin) [A8]. The selection of DP-02 holds in every case because the points differ only in the weight path and the buffer; what does not hold is the WL-01 energy margin, which depends on the per-operation energy and the static power: RISK-017 stays open and the energy model must be calibrated on the FPGA prototype. The crypto KPIs are cycle counts and do not depend on these constants (`workload-analysis.md` [A5]).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): production area leaves (NVM 1.2, radio 1.2, application SRAM 0.45, PMU and ADC 0.5, secure subsystem 0.25, NPU 0.05, application core 0.03, bus and peripherals 0.15, IO ring 0.4 mm²), the 5.0 mm² die root with a 10 % margin, the per-inference energy leaves.
- [S2] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS), its A22: 50 % NPU utilisation on the DS-CNN layers as a planning value.
- [S3] ADR-0001 (`docs/decisions/ADR-0001-pilot-fit-in-fixed-2x2-tiles.md`), its A2: about 600 GE per INT8 MAC lane.

## Assumptions

- [A1] Area per MAC 420 µm² = 600 GE per lane [S3] × 0.7 µm² per gate equivalent, an estimate for a 40 nm standard-cell library (no 40 nm library data in this project; Low confidence).
- [A2] Engine buffer 5,000 µm² per KB, above the 3,516 µm² per KB implied by 0.45 mm² for 128 KB [S1], because a few-KB macro or latch array carries more periphery per bit.
- [A3] Fixed area 4.194 mm² = every S3 production leaf except the NPU (4.18 mm² [S1]) plus 0.014 mm² for the engine's control, requantisation and DMA (20 kGE × 0.7 µm²). The shared-bus point DP-01 gets half the dedicated port's 128 MB/s because the CPU, DMA and radio share the bus; a wider NVM read path (DP-04) has no area or power term in the model.
- [A4] 1.5 pJ per INT8 operation, including operand delivery from the engine buffer, control and clock, at 40 nm and about 1.1 V; an estimate, Low confidence (the S3 budget allows about 7 pJ per operation for the non-NVM parts of WL-01 [S1]).
- [A5] 25 pJ per byte read from embedded NVM, an estimate; the S3 budget allows about 49 pJ per byte for WL-04's weights [S1].
- [A6] 1.5 mW of static power during an inference: leakage of the die, the clock tree, the bus and the application core waiting in WFI; an estimate.
- [A7] Utilisation 0.5 [S2] for every point; the builtin engine has one utilisation per technology, not per dataflow, so DP-02 and DP-03 model the same speed.
- [A8] Sensitivity values from `npu-perf kpi --no-record` runs on 2026-12-16 with the constants named in section 4 (not recorded, so no run ID; reproduce by editing `[tech]`).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Four design points from RUN-92c7ddcbfb; DP-02 selected by the chief architect over the objective's DP-04; sensitivity check |
