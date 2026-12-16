# CN-4K design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-DESIGN-SPACE | 0.2 | Draft | 2026-12-16 | performance-modeler |

**Inputs:** `perf/model.toml`, `perf/arch.toml`, `perf/pilot/arch.toml`, `perf/sensitivity/arch-pessimistic.toml`, CLIENTNPUIP-AP-ARCHITECTURE-SELECTION (candidates CAND-01 to CAND-04), CLIENTNPUIP-PR-PPA-BUDGET and CLIENTNPUIP-PR-SRS (frozen at G2).

## 1. Objective and constraints

- Objective: maximise `decode_tokens_per_s` on WL-01, the first `Must` performance requirement on a workload (REQ-PERF-003) [S3].
- Constraints: core area at most 1.5 mm² (REQ-AREA-001, the PPA budget's Area (production) root) and power at most 1.5 W on WL-11 (REQ-PWR-001, the Power (production) root) [S1][S3]. Every point below is feasible (RUN-15fde73ddd).
- Technology constants (`[tech]` in `perf/arch.toml`), 5 nm-class reference node: 97.66 µm² per MAC and 268.6 µm² per KiB of SRAM from the PPA budget's area leaves (0.40 mm² for 4096 MACs, 0.55 mm² for 2048 KiB) [S1]; 0.35 mm² of fixed area [S1][A1]; 0.11 pJ per operation [A2]; 2 pJ per external byte on the NPU side [A3]; 50 mW of static power, the PPA budget's clock-tree and leakage leaf [S1]; utilisation 0.5, the catalogue's sanity-check value [S2][A4].
- The model holds one fixed area and one utilisation for every point, so candidates that differ only in organisation (control, non-GEMM engines, interconnect) get the same modelled area and throughput here; CLIENTNPUIP-AP-ARCHITECTURE-SELECTION scores those differences from the survey and states their area deltas.

## 2. Design-point table

Production points (5 nm-class, RUN-15fde73ddd) and the pilot slice (Sky130, RUN-710b35648f). The chief architect's selection is the single `Yes` row; the sweep's own objective best is DP-05 (section 3). DP-51, the slice the shuttle tile builds, is the `Pilot` row (section 5).

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 4096 | 1400 | 2048 | 64 | INT8, W4A8, W4A16, FP16 | 11.47 | 1.3 | 0.7075 | Yes | RUN-15fde73ddd |
| DP-02 | weight-stationary | 4096 | 1250 | 2048 | 64 | INT8, W4A8, W4A16, FP16 | 10.24 | 1.3 | 0.6371 | No | RUN-15fde73ddd |
| DP-03 | vector | 4096 | 1000 | 2048 | 64 | INT8, W4A8, W4A16, BF16 | 8.192 | 1.3 | 0.5197 | No | RUN-15fde73ddd |
| DP-04 | other | 4096 | 1400 | 2048 | 64 | INT8, W4A8, W4A16, FP16 | 11.47 | 1.3 | 0.7075 | No | RUN-15fde73ddd |
| DP-05 | weight-stationary | 4096 | 1400 | 2048 | 128 | INT8, W4A8, W4A16, FP16 | 11.47 | 1.3 | 0.7075 | No | RUN-15fde73ddd |
| DP-06 | weight-stationary | 4096 | 1400 | 2048 | 34 | INT8, W4A8, W4A16, FP16 | 11.47 | 1.3 | 0.7075 | No | RUN-15fde73ddd |
| DP-51 | weight-stationary | 16 | 50 | 0 | 0.05 | INT8, W4A8 | 0.0016 | 0.08034 | 0.006476 | Pilot | RUN-710b35648f |

Power is the highest average power over the modelled workload phases; area is MACs and SRAM at the `[tech]` densities plus the fixed area. DP-51 uses the Sky130 constants of `perf/pilot/arch.toml` [S5][S6][A8].

## 3. Comparison

- DP-01 (CAND-01 at a 1.4 GHz design clock) and DP-02 (the same array at the SRS floor of 1.25 GHz) differ only in clock: DP-01 has 11.47 TOPS of peak against 10.24 (RUN-15fde73ddd), the 12% clock margin that gives KPI-01 and KPI-02 their margin, and its WL-11 rate is 701 against 625.9 inferences/s (RUN-15fde73ddd), so only DP-01 holds REQ-PERF-009 with the G3 margin.
- DP-03 (CAND-02, programmable vector and matrix cores at 1.0 GHz [A5]) has 8.192 TOPS of peak (RUN-15fde73ddd), below the 10.24 TOPS of REQ-PERF-001 [S3], and 500.7 WL-11 inferences/s (RUN-15fde73ddd), below 600.
- DP-04 (CAND-03, four engines sharing the scratchpad) models the same as DP-01 because the model cannot see the engine split; its extra vector DSPs and interconnect area are scored in the selection.
- DP-05 (CAND-04, four AXI managers) doubles WL-01 decode to 65.59 tokens/s against 32.79 for DP-01 (RUN-15fde73ddd) and is the objective's best point, but it needs four 256-bit managers where REQ-IF-001 fixes two [S3]; decode already passes with 173% margin at 64 GB/s (CLIENTNPUIP-AP-PERFORMANCE-MODEL, KPI-03), so the extra bandwidth buys nothing the specification asks for.
- DP-06 is DP-01 on a licensee system that gives the NPU 34 GB/s [A6]: WL-01 decode still reaches 17.42 tokens/s (RUN-15fde73ddd), above the 12 tokens/s of REQ-PERF-003 [S3]; this answers the S4 action of RISK-016.
- Prefill and the vision and benchmark loads are compute-bound on every production point and decode is memory-bound (CLIENTNPUIP-AP-ROOFLINE), so MACs and clock set time to first token and WL-11, and DRAM bandwidth sets decode.

## 4. Sensitivity

- A pessimistic corner (utilisation 0.4, 0.16 pJ per operation, 4 pJ per byte, 100 mW static [A9]) is recorded as RUN-efc4f093bb. At DP-01, WL-01 decode stays at 32.79 tokens/s because decode is memory-bound, WL-02 time to first token rises to 180.8 ms (target 500 ms) and WL-11 power to 0.8505 W (target 1.5 W), but WL-11 throughput falls to 560.8 inferences/s, below the 600 of REQ-PERF-009 (RUN-efc4f093bb).
- REQ-PERF-009 (Should) therefore needs a sustained utilisation of at least 0.43 on ResNet-50 at 1.4 GHz [A10]; this is the thinnest assumption behind any KPI and goes to the risk register (RISK-017).
- The selection holds in the pessimistic corner: DP-03 still misses REQ-PERF-001 and DP-01 still leads the feasible two-port points.

## 5. Pilot point

- DP-51 is CAND-01's 4x4 slice on Sky130 (ADR-0001 option A): 16 MACs at 50 MHz, no SRAM, operands streamed over the 8-bit IO at 0.05 GB/s; its modelled cell area of 0.08034 mm² and 0.006476 W (RUN-710b35648f) equal the PPA budget's pilot leaves [S5]. It is the `Pilot` design point and is feasible in its run: its KPIs, evaluated with `perf/pilot/` (RUN-9e399ebfb3), are rows of the KPI table of CLIENTNPUIP-AP-PERFORMANCE-MODEL, and its sweep run differs from the production sweep because the pilot uses the Sky130 constants.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): Area (production) leaves MAC array 0.40 mm², local SRAM 0.55 mm², non-GEMM unit 0.10, DMA and AXI ports 0.12, control processor 0.08, debug and isolation 0.05 mm², root 1.5 mm²; Power (production) root 1500 mW with a 50 mW clock-tree and leakage leaf; assumption A7: about 0.16 pJ per INT8 MAC in the array, SRAM access about a third of that.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (CLIENTNPUIP-PR-WORKLOAD-CATALOGUE), sanity checks: 50% utilisation for prefill and ResNet-50.
- [S3] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001 10.24 TOPS, REQ-PERF-003 12 tokens/s, REQ-PERF-009 600 inferences/s, REQ-CLK-001 at least 1.25 GHz, REQ-IF-001 two 256-bit AXI4 managers, REQ-MEM-003 64 GB/s, REQ-AREA-001 1.5 mm², REQ-PWR-001 1500 mW.
- [S4] CLIENTNPUIP-AP-SOTA-SURVEY: REF-samsung-5nm-npu at 13.6 TOPS/W on 5 nm; REF-intel-npu4 at 48 TOPS from 6 × 2048 MACs.
- [S5] Project file `docs/product-research/requirements/ppa-budget.md`, pilot trees: processing elements 44,000 µm² for 16 MACs, skew registers 3,844, requantisation 7,000, non-GEMM 13,100, control and IO 12,400 µm²; MAC array 3.0 mW, non-GEMM 1.0, requantisation 0.5, control and IO 1.5, clock tree 1.5 mW; root 144,288 µm² with 40% margin.
- [S6] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: option A, 4x4 array, 1.6 GOPS at 50 MHz.

## Assumptions

- [A1] Fixed area 0.35 mm² is the sum of the PPA budget's non-MAC, non-SRAM leaves (0.10 + 0.12 + 0.08 + 0.05) [S1], the same for every point because `[tech]` has one fixed area.
- [A2] 0.11 pJ per operation: 0.16 pJ per INT8 MAC is 0.08 pJ per operation, plus SRAM access at about a third of it, 0.107, rounded up [S1]; REF-samsung-5nm-npu's 13.6 TOPS/W [S4] is about 0.074 pJ per operation, so the constant is conservative against measured 5 nm silicon.
- [A3] 2 pJ per external byte covers the NPU-side AXI managers, DMA and on-chip transport only; DRAM device energy is excluded, as the catalogue's NPU-rail energy metric excludes it [S2]. At WL-01's 64 GB/s it is 0.128 W, near the PPA budget's 120 mW DMA and AXI leaf [S1].
- [A4] Utilisation 0.5 is the catalogue's value [S2]; a cycle-level cross-check of the 64x64 array is planned before G4 (CLIENTNPUIP-AP-PERFORMANCE-MODEL, section 4).
- [A5] A programmable RISC-V vector and matrix core is taken to close at 1.0 GHz on the reference node, below a fixed-function array; no surveyed source states a Coral NPU clock.
- [A6] A 64-bit LPDDR5X-8533 system peaks at 8533 MT/s × 8 bytes = 68.3 GB/s; the NPU is taken to get half of it sustained, 34 GB/s, beside the CPU and GPU.
- [A7] DP-01's design clock of 1.4 GHz is 12% above the REQ-CLK-001 floor [S3]; REF-intel-npu4's 48 TOPS from 6 × 2048 MACs implies MAC arrays near 1.95 GHz on a recent client node [S4], so 1.4 GHz on a 5 nm-class node is within the state of the art.
- [A8] Pilot constants: 2,750 µm² per processing element and 36,344 µm² of fixed area [S5][S6]; 3.0 mW for 1.6 GOPS is 1.875 pJ per operation; the other pilot power leaves, 4.5 mW, are static power; 20 pJ per byte over the tile IO; utilisation 0.5 of the 4x4 array.
- [A9] Pessimistic corner of section 4: the PPA budget's array-only 0.16 pJ per MAC doubled per operation, twice the per-byte and static costs, and utilisation lowered by a fifth.
- [A10] 600 inferences/s × 8.18 GOP = 4.908 TOPS, which is 0.428 of DP-01's 11.47 TOPS peak (RUN-15fde73ddd).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-15fde73ddd, the pilot sweep RUN-710b35648f and the sensitivity sweep RUN-efc4f093bb; DP-01 selected by the chief architect |
| 0.2 | 2026-12-16 | performance-modeler | DP-51 marked as the `Pilot` design point; its KPIs move into the KPI table (RUN-9e399ebfb3) |
