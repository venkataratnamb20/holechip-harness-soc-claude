# SIM-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-DESIGN-SPACE | 0.2 | Draft | 2026-12-17 | performance-modeler |

Each candidate SoC organisation of `architecture-selection.md` modelled as one design point by `npu-perf sweep` (RUN-66408c2f42, engine version 3) from `perf/arch.toml` and `perf/model.toml`. For a microcontroller the axes are the ML engine's organisation, its local buffer, the bandwidth of its weight path from NVM, and the secure subsystem's engines; the MAC count and clock are fixed by REQ-PERF-003 (16 MACs) and REQ-PERF-009 (64 MHz).

## 1. Objective and constraints

- Objective: minimise WL-04 latency (REQ-PERF-002), the ML workload whose time depends most on the point, because it is bandwidth-bound (`workload-analysis.md`).
- Constraints: cell area at most 4.5 mm², the 5.0 mm² root of REQ-AREA-002 less its 10 % margin [S1]; WL-01 latency at most 10 ms (REQ-PERF-001); WL-04 latency at most 5 ms (REQ-PERF-002); WL-01 energy at most 0.06 mJ at the supply (REQ-PWR-001); WL-10 at most 20 ms (REQ-PERF-006).
- Technology: a 40 nm ultra-low-power production node (REQ-PROC-002) for which no foundry data exists yet (RISK-013); every constant is an estimate [A1] to [A10] with the S3 budget as its anchor [S1].
- Supply plane: the energy constants describe the 1.1 V core rail; every power and energy figure of the run is referred to the 3.0 V supply the SRS names through `regulator_efficiency` = 0.85 [A10].

## 2. Design points

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 16 | 64 | 2 | 0.064 | INT8 | 0.002048 | 4.194 | 0.005496 | No | RUN-66408c2f42 |
| DP-02 | weight-stationary | 16 | 64 | 4 | 0.128 | INT8 | 0.002048 | 4.446 | 0.005985 | Yes | RUN-66408c2f42 |
| DP-03 | vector | 16 | 64 | 32 | 0.128 | INT8 | 0.002048 | 4.436 | 0.007418 | No | RUN-66408c2f42 |
| DP-04 | weight-stationary | 16 | 64 | 4 | 0.256 | INT8 | 0.002048 | 4.442 | 0.01021 | No | RUN-66408c2f42 |

One point per candidate: DP-01 is CAND-04, DP-02 CAND-01, DP-03 CAND-02 and DP-04 CAND-03 (the comment above each `[[point]]` of `perf/arch.toml` says the same). "DRAM (GB/s)" is the weight path from the embedded NVM; "SRAM (KB)" is the engine's local buffer or tightly coupled memory. "Area (mm2)" is cell and macro area, including each point's crypto engines and secure core (`[[point.engine]]` areas); the die adds placement and routing (`pd-plan.md`). "Power (W)" is the highest supply-referred power over the point's workloads. DP-02, DP-03 and DP-04 are feasible in RUN-66408c2f42; DP-01 is not (WL-10, section 3). The sweep's objective picks DP-04; the chief architect selects DP-02 (section 3 and ADR-0007).

## 3. Comparison

All figures from RUN-66408c2f42, supply-referred:

| Point (candidate) | WL-01 latency | WL-01 energy | WL-04 latency | WL-04 energy | Boot (WL-08) | CCM (WL-09) | ECDH (WL-10) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 (CAND-04) | 2.900 ms | 15.94 µJ | 4.363 ms | 16.91 µJ | 145.6 ms | 5,374 packets/s | 209.9 ms |
| DP-02 (CAND-01) | 2.893 ms | 15.93 µJ | 2.182 ms | 13.06 µJ | 20.81 ms | 10,738 packets/s | 10.97 ms |
| DP-03 (CAND-02) | 4.336 ms | 29.21 µJ | 2.182 ms | 16.18 µJ | 20.81 ms | 10,738 packets/s | 10.97 ms |
| DP-04 (CAND-03) | 2.890 ms | 15.92 µJ | 1.091 ms | 11.13 µJ | 19.87 ms | 10,738 packets/s | 10.97 ms |

- **DP-01 (CAND-04, engine on the shared system bus, 8-bit serial AES, P-256 in software).** Weights reach the engine over the shared bus at half the dedicated port's rate [A3]: WL-04 takes 4.363 ms, inside 5 ms with 13 % headroom, while the bus is busy for the whole inference. Its secure subsystem misses three requirements in the model: ECDH 209.9 ms (REQ-PERF-006, 20 ms), secure boot 145.6 ms (REQ-PERF-004, 50 ms) and 5,374 packets/s (REQ-PERF-005, 7,969) [A8][A9]. Infeasible.
- **DP-02 (CAND-01, command-driven engine with a dedicated 32-bit NVM weight port).** WL-01 in 2.893 ms and 15.93 µJ, WL-04 in 2.182 ms; every crypto workload inside its target. Selected.
- **DP-03 (CAND-02, 16-lane vector unit inside the application core with a 32 KB TCM).** The vector unit's lower utilisation (0.6 against 0.9, [A7]) and the awake core (2.5 mW static against 1.5 mW, [A6]) cost WL-01 50 % more time (4.336 against 2.893 ms) and 83 % more energy (29.21 against 15.93 µJ). Its area fits only because the TCM is carved out of the 128 KB application SRAM [A3].
- **DP-04 (CAND-03, fixed-function crypto engines and a 64-bit NVM weight port).** Halves WL-04 to 1.091 ms and has the highest power, 10.21 mW, because the NVM energy is spent in half the time. Its fixed SHA-256 engine is 5 % faster on secure boot [A8]. The objective picks it because it sees only the ML path; CAND-03 is rejected on REQ-SEC-006 (no programmable big-number engine, `architecture-selection.md`), and a wider port on CAND-01 would buy WL-04 margin the specification does not ask for (56 % at DP-02, KPI-02) with 0.03 mm² of the 0.054 mm² area headroom [A3].

## 4. Sensitivity

Recorded KPI runs at DP-02 with one input changed (each file under `perf/sensitivity/` is `perf/arch.toml` with DP-02 only):

| Case | Changed | KPI-01 WL-01 latency | KPI-03 WL-01 energy | KPI-04 WL-04 energy | Run |
| --- | --- | --- | --- | --- | --- |
| Base (buck, η 0.85) | — | 2.893 ms, 71.07 % | 15.93 µJ, 73.46 % | 13.06 µJ, 70.98 % | RUN-d7dfb43097 |
| Linear regulator at 3.6 V | η = 1.1 / 3.6 = 0.3056 | 2.893 ms, 71.07 % | 44.3 µJ, 26.17 % | 36.32 µJ, 19.29 % | RUN-ec2ec4d7ec |
| Linear regulator at 1.7 V | η = 1.1 / 1.7 = 0.6471 | 2.893 ms, 71.07 % | 20.92 µJ, 65.13 % | 17.15 µJ, 61.89 % | RUN-43ae7e8e71 |
| Pessimistic constants | utilisation 0.5, 6 pJ per operation, 50 pJ per NVM byte, 3 mW static, η 0.80 | 5.202 ms, 47.98 % | 61.13 µJ, -1.877 % | 29.6 µJ, 34.23 % | RUN-4e03c9f147 |

Margins are those the runs report. Every requirement holds at both supply ends on either regulator topology, the worst being KPI-04 at 19.29 % with a linear regulator from 3.6 V. Only the combination of every pessimistic constant breaks KPI-03, by 1.877 %; with the derived utilisation of 0.9 and the other pessimistic values the energy is 52.5 µJ [A11]. The selection of DP-02 holds in every case, because the points differ in the weight path, the ML engine's organisation and the secure subsystem, not in these constants. What does not hold at the pessimistic corner is the WL-01 energy: RISK-017 stays open until the FPGA prototype measures cycles and the node's energy data arrive.

## 5. Technology constants

| Constant (`perf/arch.toml`) | Value | Basis |
| --- | --- | --- |
| area_per_mac_um2 | 420 | 600 GE per INT8 MAC lane [S3] × 0.7 µm² per GE [A1] |
| area_per_kb_sram_um2 | 5,000 | small buffer macro with its periphery [A2] |
| area_fixed_mm2 | 4.056 | every block except the NPU, AES, hash and public-key engines and the secure core [A3] |
| extra_area_mm2 (NPU) | 0.018 | sequencer, requantisation, pooling, keyword detection, weight DMA [A3] |
| energy_per_op_pj | 1.6 | 1.5 with buffer delivery plus 0.11 of SRAM activation traffic [A4] |
| energy_per_byte_dram_pj | 25 | embedded-NVM read energy [A5] |
| static_power_mw | 1.5 | leakage, clock tree, bus and the core in WFI during an inference [A6] |
| utilization | 0.9 | the NPU's cycle schedule [A7] |
| crypto engines | 1 operation per engine cycle | published cycle counts at their clocks; energy per cycle and areas [A8] |
| regulator_efficiency | 0.85 | integrated buck converter, 3.0 V to the 1.1 V core [A10] |

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): production area leaves (NVM 1.2, radio 1.2, application SRAM 0.45, PMU and ADC 0.5, secure subsystem 0.25, NPU 0.05, application core 0.03, bus and peripherals 0.15, IO ring 0.4 mm²), the 5.0 mm² die root with a 10 % margin, the per-inference energy leaves.
- [S2] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS): its A22, a 50 % NPU utilisation as a planning value for S4 to replace; REQ-PWR-012, a 1.7 V to 3.6 V supply; its A26, energies at 3.0 V.
- [S3] ADR-0001 (`docs/decisions/ADR-0001-pilot-fit-in-fixed-2x2-tiles.md`), its A2: about 600 GE per INT8 MAC lane.
- [S4] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` (56 cycles per masked AES-128 block, about 136 kGE), accessed 2026-12-16.
- [S5] S. Banik, A. Bogdanov and F. Regazzoni, "Atomic-AES", IACR ePrint 2016/927, https://eprint.iacr.org/2016/927, as cited in SECUREIOTMCU-PR-WORKLOAD-CATALOGUE (its S7): 8-bit serial AES in about 2,645 GE and 226 cycles per block.
- [S6] CHIPS Alliance, Caliptra hardware specification, https://raw.githubusercontent.com/chipsalliance/caliptra-rtl/main/docs/CaliptraHardwareSpecification.md, source pack `caliptra-hw-spec` (SHA256 of a 1 KiB message in 1,163 cycles), accessed 2026-12-16.

## Assumptions

- [A1] Area per MAC 420 µm² = 600 GE per lane [S3] × 0.7 µm² per gate equivalent, an estimate for a 40 nm standard-cell library (no 40 nm library data in this project; Low confidence). The vector unit's lanes (DP-03) are taken at 600 µm² for their register-file operand ports.
- [A2] Engine buffer 5,000 µm² per KB, above the 3,516 µm² per KB implied by 0.45 mm² for 128 KB [S1], because a few-KB macro carries more periphery per bit; a 32 KB TCM (DP-03) is taken at the 3,516 µm² per KB of the larger macro.
- [A3] Fixed area 4.056 mm²: the block budget's production leaves (`block-budget.md`: 4.446 mm²) less the NPU (0.0447), the AES engine with GHASH (0.10), the SHA-2 and HMAC engine (0.021), the big-number engine (0.124) and the secure core (0.10). DP-01 has no second NVM read port (0.02 mm² less, an estimate) and half the dedicated port's bandwidth on the shared bus; DP-04's 64-bit port adds 0.03 mm² of sense amplifiers and wiring (an estimate). DP-03's 32 KB TCM is part of the 128 KB application SRAM, so 32 KB of the SRAM leaf (0.1125 mm²) moves from the fixed area into the point's buffer.
- [A4] 1.5 pJ per INT8 operation, including operand delivery from the engine buffer, control and clock, at 40 nm and about 1.1 V (Low confidence; the S3 budget allows about 7 pJ per operation for the non-NVM parts of WL-01 [S1]), plus SRAM activation traffic: WL-01 moves about 242,000 bytes between the engine and the application SRAM per inference (each layer's inputs once per 16-channel group where the schedule re-reads them, its outputs once) at about 2.5 pJ per byte for a 32-bit access, 0.6 µJ, which is 0.11 pJ per operation. The vector unit (DP-03) is taken at 2.5 pJ per operation for instruction fetch and register-file traffic.
- [A5] 25 pJ per byte read from embedded NVM, an estimate; the S3 budget allows about 49 pJ per byte for WL-04's weights [S1].
- [A6] 1.5 mW of static power during an inference: leakage of the die, the clock tree, the bus and the application core waiting in WFI; an estimate. In the Listening state the core is powered off, so this over-states the static energy of a listening inference. DP-03 keeps the core executing (2.5 mW).
- [A7] Utilisation from the NPU's schedule (16 lanes, one 16-output-channel group at a time; one activation byte broadcast to the lanes for convolutions and dense layers, 16 activation bytes per cycle for depthwise layers; weights double-buffered per group): WL-01 needs 166,548 ideal cycles (2,656,768 MACs ÷ 16 plus 500 cycles of pooling) and 12,496 cycles of overhead (2 cycles per accumulation pass × 4,501 passes, 320 cycles for the first weight group, 176 for 22 descriptors, 2,646 for the per-channel quantisation tables at 2 bytes per cycle, 352 for layer start and drain), so 166,548 ÷ 179,044 = 0.930. The model uses 0.9 to allow for SRAM-port contention with the radio DMA and the CPU. The vector unit (DP-03) is taken at 0.6 for SIMD issue, address arithmetic and loop overhead (Low confidence).
- [A8] Crypto engines at one operation per engine cycle and utilisation 1 (the workloads give cycles); energy per cycle 30 pJ for the masked AES and the big-number engine (about 130 kGE switching at 20 % activity and about 1.2 fJ per gate at 1.1 V), 8 pJ for the SHA-2 engine, 15 pJ for the secure core, 4 pJ for an 8-bit serial AES (estimates). Areas: masked AES with GHASH 0.10 mm² (136 kGE [S4] at 0.7 µm² plus about 6 kGE of GHASH), SHA-2 and HMAC 0.021, big-number engine 0.124, secure core 0.10 (`block-budget.md`), 8-bit serial AES 0.002 mm² [S5], fixed-function ECC 0.09 mm² (an estimate). CAND-04's serial AES runs a block in 226 cycles [S5] against 56 [S4], a rate of 0.2478; CAND-03's fixed SHA-256 engine hashes 1 KiB in 1,163 cycles [S6] against 1,280, a rate of 1.1006.
- [A9] CAND-04 runs P-256 in software on the 32 MHz secure core at ten times the big-number engine's cycle count (rate 0.1, `architecture-selection.md` its A2: a judgement, no measured figure). CAND-03's fixed engine is taken at the big-number engine's P-256 cycle count; the survey has only its P-384 figure.
- [A10] Regulator: SIM-1's PMU is an integrated buck converter with an external inductor (the S3 pin budget keeps two DC-DC pins, `interfaces.md`) that converts the 1.7 V to 3.6 V supply (REQ-PWR-012) to the 1.1 V core rail, taken at 85 % efficiency at the 1 to 6 mA load of an inference (Low confidence: no 40 nm PMU data or pinned converter datasheet; a buck's efficiency at milliamp loads is typically 80 % to 90 %). Section 4 bounds the alternative of a linear regulator, whose efficiency is the voltage ratio.
- [A11] KPI-03 with utilisation 0.9 and the other pessimistic values: time 2.893 ms; energy (5.322 million operations × 6 pJ + 27,308 bytes × 50 pJ + 3 mW × 2.893 ms) ÷ 0.80 = (31.93 + 1.37 + 8.68) µJ ÷ 0.80 = 52.5 µJ.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Four design points (an engine-version-1 run, superseded); DP-02 selected by the chief architect over the objective's DP-04; sensitivity check |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-66408c2f42): one point per candidate with consistent labels; secure subsystems as engines with their own clocks, so CAND-04's crypto misses show in the model; utilisation derived from the NPU schedule (0.9) and the vector unit's (0.6) instead of the 0.5 planning value; SRAM traffic in the energy per operation; supply-referred energy through a buck converter (η 0.85); sensitivity recorded as runs at both supply ends and at pessimistic constants; area constants from the S5 block budget, secure-domain growth included |
