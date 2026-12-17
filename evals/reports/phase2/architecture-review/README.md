# Architecture evaluation of the five examples

16 December 2026 · plugin 0.5.0 · after the hardening rounds of [../report.md](../report.md)

**Round 1.** Round 2, after plugin 0.6.0 and a rework of every example, is in [round2/README.md](round2/README.md): the mean rose from 22.4 to 26.8 of 40.

This evaluation tests and reviews the architecture work of every example: main stage 2, that is S4 architecture and S5 micro-architecture. It has two parts:
- deterministic tests, which anyone can re-run;
- an independent review of each project by a fresh agent acting as `gate-reviewer`.

The reviewers judged the evidence only, on one rubric (8 criteria, 0–5 each, 40 in all), and gave a verdict per gate.

## Results at a glance

| Example | G3 checks | G4 checks | Runs reproduce | Rubric (of 40) | G3 review | G4 review |
| --- | --- | --- | --- | --- | --- | --- |
| [adas-vision-soc](adas-vision-soc.md) | 17/17 | 14/14 | 10/10 | 21 | fail | fail |
| [client-npu-ip](client-npu-ip.md) | 17/17 | 14/14 | 8/8 cited (1 uncited stale) | 20 | fail | fail |
| [edge-llm-m2](edge-llm-m2.md) | 17/17 | 14/14 | 5/5 | 25 | fail | fail |
| [secure-iot-mcu](secure-iot-mcu.md) | 17/17 | 14/14 | 4/4 | 23 | fail | fail |
| [smart-camera-soc](smart-camera-soc.md) | 17/17 | 14/14 | 6/6 | 23 | fail | fail |

The G4 reviews are pre-reviews, because G3 is not passed in any project.

Every automated check passes, and every number the reviewers re-derived by hand matches its run. Yet every reviewed project fails G3 and G4 on required human-judgement items. The harness produces consistent, reproducible, traceable evidence. What it does not yet produce is architectures a senior reviewer would sign. The weak spots are the same across projects, so they point at the method, not at one run.

## Deterministic tests

Run on the committed examples. Every line below passed on all five projects:

| Test | Result |
| --- | --- |
| `npu-gate check G3` / `G4` | 17/17 and 14/14 everywhere |
| `npu-gate ci` | passes |
| `npu-perf check` (cited runs fresh) | fresh everywhere |
| Re-running every recorded run from its inputs (`--no-record`) | 33 of 34 reproduce exactly: 12 sweeps, 7 workloads, 9 KPI runs and 5 golden runs (the golden runs re-ran their test suites). The 34th is an old client-npu-ip pilot KPI run that no document cites any more; its inputs changed in the fix round, so it is correctly stale. The sweeps reproduce every number; the current engine only adds two resolved fields per point (`utilization`, `regulator_efficiency`). |
| `npu-lint` on every perf TOML, UPF and RDL file | clean |
| `regmap.py --check` (register table against the SystemRDL) | no drift |
| `upf_draft.py --check`, `selection_matrix.py check` | pass |
| `npu-trace validate docs/architecture-and-plan` | passes |
| `npu-source check` (every downloaded source against its SHA-256) | 42 of 42 unchanged |
| `evals/score_phase2.py` | mean 99.8 / 100 ([../summary.md](../summary.md)) |

## Rubric

Scores are 0–5 per criterion.

| Criterion | adas | client | edge | secure | smart | Mean |
| --- | --- | --- | --- | --- | --- | --- |
| 1 State-of-the-art coverage | 3 | 3 | 2 | 3 | 3 | 2.8 |
| 2 Candidate diversity, selection rigour | 3 | 3 | 3 | 3 | 3 | 3.0 |
| 3 Specification compliance | 3 | 3 | 4 | 3 | 3 | 3.2 |
| 4 Model fidelity | 2 | 2 | 3 | 2 | 2 | 2.2 |
| 5 Numerics and golden-model coverage | 2 | 1 | 2 | 3 | 2 | 2.0 |
| 6 ISA, programming model, HW/SW partition | 3 | 3 | 4 | 2 | 3 | 3.0 |
| 7 Micro-architecture completeness | 2 | 2 | 3 | 3 | 3 | 2.6 |
| 8 Verification, DFT and PD plans | 3 | 3 | 4 | 4 | 4 | 3.6 |
| **Total (of 40)** | **21** | **20** | **25** | **23** | **23** | **22.4** |

## What held up in every review

- **References:** all 28 checked were confirmed against their sources: pinned files, or web pages fetched by the reviewer. The only problems were two confidence ratings that should have been lower, one quoted ratio missing its clock context, one dataflow label (Gemmini supports both stationarities) and one Peak TOPS left as `n/a` although it is published.
- **KPIs:** every one re-derived by hand matched its run exactly. That covers decode tokens/s and time to first token for edge-llm-m2, frame rates for smart-camera-soc, latency, energy and crypto timings for secure-iot-mcu, four KPIs at the production and pilot points for client-npu-ip, and three KPIs for adas-vision-soc.
- **Selection matrices:** they recompute. Re-weighting them as the reviewers judged right never changed a decision.
- **Crypto golden model:** extra standard vectors that the project's own tests do not use all match: FIPS 197 C.3, SP 800-38C Example 2 and a NIST P-256 ECDH vector.
- **Verification, DFT and PD plans:** the strongest criterion (3.6 of 5).

## Why every project fails its gates

The same failures appear in every project.

1. **Golden-model coverage (mean 2.0).**
   - The four transformer projects copied the golden-model template before the softmax fix. Their UINT8 softmax has no row-length guard and no row-sum check: rows of production length sum to 0 (edge, client) or to as much as 1.56 (smart-camera).
   - Vectors stop at toy sizes: GEMM K ≤ 16, softmax rows ≤ 32 and 72 convolution terms, against production sizes of 640 to 4,608.
   - Operators the hardware implements have no golden function: element-wise ADD, CONCAT, ARGMAX, pooling (including padded max pooling), causal mask, SwiGLU gate, first-layer convolution, and the AES CBC/CTR/GCM modes.
2. **Model fidelity (2.2).**
   - Technology constants are back-derived from the S3 budget, so the area KPI cannot fail, or are borrowed from another node (22FFL FinFET for 22 nm planar).
   - Utilisation is still the S3 placeholder, or an unvalidated 0.40.
   - Synthesis area stands in for die area.
   - Energy is computed at the core rail while the targets are at the supply, and at the typical corner for a worst-case target.
   - Each phase is costed from its total intensity, which hides memory-bound operators: costed per operator, one adas KPI misses its target (11.83 ms against 11 ms).
   - Power is not evaluated at the worst-case rate.
   - Margins come from design knobs set above the frozen specification: a 1.4 GHz design clock against a frozen 1.25 GHz, or extra MACs on a pure peak-TOPS requirement.
3. **Survey depth (2.8).** Each survey names every S2 competitor, as G3 now requires. But each also calls disclosed architectures "gaps": Axelera Metis, Qualcomm Hexagon, the TI AM62A NPU, the Silicon Labs EFR32MG24 accelerator and the Renesas CNN accelerator (presented at ISSCC 2021).
4. **Micro-architecture completeness (2.6).**
   - Ports lack counterparts and memory control pins.
   - Firmware registers are missing.
   - No sign-off lines are recorded.
   - A weight-stationary array has no accumulator storage for reductions longer than its 64 rows.
   - Power intent conflicts with the frozen power states:
     - the "Listening" state powers off the core that runs the keyword-spotting front end;
     - a doorbell can't wake the core;
     - DRAM RESET_n is clamped low in self-refresh;
     - in standby, the safety island's only path to the PMIC watchdog, CAN and the power controller is switched off.
   - The ASIL B image pipeline, CPUs and interconnect have no safety mechanism.
5. **KPI honesty.**
   - Some KPI rows are contrived.
   - One pilot KPI below the margin was left out of the table.
   - One KPI stands in for a four-core configuration that was never designed.

## Harness backlog from the reviews

These are defects in the plugin, separate from the projects:

| # | Defect | Suggested fix |
| --- | --- | --- |
| 1 | Template fixes never reach projects that already copied `model/` | `npu-perf golden` warns when a probability function has no row-sum entry or vectors are shorter than the sizes the SRS names; a migration note per template version |
| 2 | Nothing ties ISA opcodes and Numerics ops to golden functions, or vectors to production sizes | A G3 check: every data-transforming ISA row maps to a Numerics row with a golden function; vector sizes reach the largest dimension in perf/model.toml |
| 3 | `kpis_met` accepts a table that drops rows of the KPI run it cites | Require every row of each cited `kpi` run in the table |
| 4 | The margin rule rewards raising design knobs above the frozen specification | Flag a design point whose clock or MAC count exceeds the frozen spec value it serves; judge margin at the specified operating point |
| 5 | Supply plane not enforced for energy and power targets | A KPI field for the target's plane; require `regulator_efficiency` when the SRS states targets at the supply |
| 6 | Partition against S3 power states (G3-H19) is only a judgement item | Check that every function's block or domain is on in every power state that uses the function |
| 7 | No port-connectivity check; sign-off lines not checked | G4 check: every inter-block port has a counterpart; sign-off lines present for the spec, port list and register map |
| 8 | `upf_draft.py` writes a blanket clamp-0, and lets a block span two domains or a pilot domain sit in the production UPF | Per-port clamp values and IO-retention exceptions; reject split blocks; pilot UPF separate |
| 9 | Performance engine: one compute roof and one precision rate per point; static power only over busy time | Several engines per point (NPU, vector, crypto) and per-precision rates; duty-cycle power for real-time loads |
| 10 | `verification_planned` skips Must requirements verified by Analysis; broad KPI Req cells inflate allocation | Require an analysis-method VP row for them; limit allocation credit to the KPI's own metric |
| 11 | The engine added result fields without bumping `engine_version` | Bump the engine version whenever results change shape |
| 12 | `as_of` set at init is ambiguous once later stages fetch sources | Record the access date per source and the stage's as-of date separately |
| 13 | The engine costs each phase from its total intensity, which hides memory-bound operators | Sum per-operator times, each at its own roof |
| 14 | Area KPIs compare cell area with die-area requirements; the production die fit is never checked | Say which area a KPI means; check the production die fit against the frozen die area |
| 15 | The CDC check cannot see crossings between blocks | With port counterparts (item 7), require a CDC row when connected ports in different blocks run on different clocks |
| 16 | The generated `allocation.md` summary line trips the harness's own evidence checker | Tag the generated line, or skip it in `npu-trace evidence` |

## Bottom line

The harness reliably forces sourced, reproducible, traceable architecture evidence: every number, reference and selection the reviewers checked was confirmed. But the examples' architectures are MVP-grade, not sign-off-grade (mean 22.4 of 40), and every gate fails on judgement.

Two changes would lift the scores most:
- golden-model coverage enforced at production sizes (backlog items 1 and 2);
- model fidelity tied to the specification's operating point and supply plane (items 4 and 5).

The examples need the rework their reviews list before G3 and G4 can be recorded.
