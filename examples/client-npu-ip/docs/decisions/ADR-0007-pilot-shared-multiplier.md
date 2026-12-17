# ADR-0007: The pilot's non-GEMM unit shares the requantiser's multiplier

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, with rtl-designer and physical-design-engineer; to be accepted by the user at G3
- Stage: S4
- Related: DP-51, KPI-52, REQ-AREA-002, REQ-PERF-012, REQ-NUM-008, BLK-mac-array, BLK-nonlinear, RISK-008, RISK-018, ADR-0001

## Context

- ADR-0001 fits the pilot slice in the fixed 4x2 Tiny Tapeout tile:
  - a 4x4 array, one time-multiplexed requantiser, skew registers, and a reduced non-GEMM unit with softmax and RMSNorm [S1];
  - about 0.0803 mm² of cells against 0.0866 mm² usable at 60% placement [S1].
- The S4 model gave the pilot area KPI (KPI-52, REQ-AREA-002, a `Must`) only a 7.2% margin, below the 10% G3 asks for. Version 0.1 left that row out of the KPI table, which the independent review flagged [S2].
- The reduced non-GEMM unit carries its own 16 x 16 multiplier, for the reciprocal and reciprocal-square-root scaling of softmax and RMSNorm. The requantiser carries another one for the output multiplier [S4].
- In the pilot, one 8-bit operand stream (REQ-IF-005) feeds either a GEMM pass (PILOT.RUN) or a non-GEMM pass (PILOT.NL), never both at once (CLIENTNPUIP-AP-ISA).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Keep both multipliers and accept the 7.2% margin with a recorded waiver | No change to the ADR-0001 fit | A `Must` KPI below the gate margin; a thin routing margin (RISK-008) | ADR-0001 |
| B | Drop the INT4-weight mode from the pilot (about 0.0024 mm², ADR-0001 A2) | Restores some margin | The pilot no longer proves the INT4 datapath licensees buy | ADR-0001 |
| C | The non-GEMM unit uses the requantiser's 16 x 16 multiplier through two 16-bit input multiplexers | Removes 6,406.1 µm² of multiplier (256 AND2 and 240 full adders) for 440.4 µm² of multiplexers and control flip-flops: 5,965.7 µm² saved [S3]; KPI-52 margin rises to 14.09% (RUN-694b72f96f) | The two passes cannot overlap, which the single operand stream never needs; one more multiplexer level on the requantiser's timing path at 50 MHz | CLIENTNPUIP-AP-DESIGN-SPACE assumption A15 |

## Decision

We choose option C:

- BLK-nonlinear's pilot sub-block drives the requantiser's multiplier through the `pilot_mul_req` and `pilot_mul_rsp` ports of BLK-mac-array (CLIENTNPUIP-AP-MICROARCH-SPEC).
- A mode bit set by PILOT.NL selects the multiplier's inputs.
- Production keeps separate multipliers, because both units run at once there.

## Consequences

- **Positive.**
  - DP-51 is 0.07438 mm² of cells, and KPI-52 passes with 14.09% margin (RUN-1f1006e717, RUN-694b72f96f).
  - The pilot keeps the INT4-weight mode and both non-GEMM operators.
- **Negative, accepted.**
  - The pilot's non-GEMM datapath differs from production by one multiplexer level. The golden functions are the same, so the bit-exact vectors still apply.
- **Follow-ups.**
  - The pilot block budget carries the new leaves (CLIENTNPUIP-AP-BLOCK-BUDGET).
  - A shared-multiplier verification row (CLIENTNPUIP-AP-VERIFICATION-PLAN).
  - RISK-008 keeps tracking the routing fill.
- **How to revisit.** If the hardened pilot misses 50 MHz (REQ-CLK-002) through the added multiplexer, register the multiplier inputs. That costs one cycle per non-GEMM element, which the 8-bit stream hides.

## Sources

- [S1] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: option A, about 0.0803 mm² of cells, 0.0866 mm² usable.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): the pilot area root; the G3 gate definition as applied by `npu-gate check G3` (`kpi_margin_pct` of 10).
- [S3] SkyWater `sky130_fd_sc_hd` liberty JSON at commit ac7fb61 (2020-11-10), source pack `sky130-hd-and2-1`, `sky130-hd-fa-1`, `sky130-hd-mux2-1`: AND2 6.256 µm², full adder 20.0192 µm², MUX2 11.2608 µm²; and the flip-flop of 20.0192 µm² (ADR-0001, source S3).
- [S4] Project file `docs/architecture-and-plan/architecture/design-space.md` (CLIENTNPUIP-AP-DESIGN-SPACE), assumption A15: the non-GEMM unit's 16 x 16 multiplier (256 AND2 and 240 full adders) and the requantiser's.
