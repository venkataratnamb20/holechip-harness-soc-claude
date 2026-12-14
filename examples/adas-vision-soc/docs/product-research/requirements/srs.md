# System requirements specification: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** AVS-1 automotive front-camera vision SoC (minimum viable product)
**Accountable:** chief-architect
**Inputs:** `docs/product-research/requirements/prd.md`, `docs/product-research/concept/mrd.md` (1.0, frozen), `docs/product-research/concept/workload-catalogue.md` (1.0)

## 1. Scope and profiles

- **Production** (`[Prod]`): the AVS-1 SoC of the deferred commercial track on a 16 nm FinFET automotive node (ADR-0002), sold to Tier-1 front-camera suppliers.
- **Pilot tile** (`[Pilot]`): the four-lane INT8 safety datapath on GlobalFoundries GF180MCU through Tiny Tapeout TTGF27a [S10] in 3x2 tiles of about 340 × 160 µm each [S9] (ADR-0001). It proves the lockstep, ECC and bit-exact numerics, not production PPA.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.
- **Automotive profile on.** The SAF area carries the safety goals, ASIL allocation, ISO 26262-5 hardware metrics [S1], the fault-handling time, the safe state and the AEC-Q100 Grade 2 mission profile [S2]; SEC carries the ISO/SAE 21434 [S5] requirements. AVS-1 is developed as a safety element out of context (SEooC) following the semiconductor guideline ISO 26262-11 [S4]: the safety goals below are assumptions of use until a Tier-1's hazard analysis confirms them.

**Safety goals assumed for the SEooC [A1]:**

| Goal | Statement | ASIL | Functions |
| --- | --- | --- | --- |
| SG-01 | AVS-1 shall not deliver an object list in which a vehicle, pedestrian or cyclist detection is corrupted or stale without flagging it | ASIL B | Camera input, image pipeline, CNN engine, DRAM path, CPU post-processing, network output (WL-01, WL-03, WL-08) |
| SG-02 | AVS-1 shall not deliver lane information that is corrupted or stale without flagging it | ASIL B | Same path for WL-04 |
| — | Traffic-sign classification (WL-06) carries no safety goal: QM | QM | Sign classifier and its output |

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`, unique and never reused. `Title` starts with the scope tag; the subject matches it.
- One `shall` per requirement. Numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- `Priority` is MoSCoW; "won't have this time" items are PRD non-goals. `Verification` is Test, Analysis, Inspection, Demonstration or Simulation. `Status` moves Draft → Proposed → Approved.
- A Rationale starting `MVP-scaled:` marks a requirement set below the market references on purpose; section 3 lists them.
- Detail files: block budgets in `ppa-budget.md`, power states in `power-states.md`, interfaces in `interfaces.md`, datasheet rows in `target-spec-sheet.md`.

## 3. MVP scale

The MRD declares AVS-1 a minimum viable, scaled-down front-camera SoC [A2]. Rows set at that scale:

| Requirement | MVP value | Market reference value | Scale |
| --- | --- | --- | --- |
| REQ-PERF-005 | 4 TOPS INT8 [A2] | EyeQ6 Lite 5 TOPS INT8 [S12]; TDA4VM 8 TOPS INT8 [S8] | 80% and 50% |
| REQ-PERF-007 | 80 MPixel/s [A2] | CV2FS up to 480 MPixel/s [S13] | about a sixth |
| REQ-PERF-010 | Two Cortex-A55-class cores at 1.2 GHz [A2] | TDA4VM two Cortex-A72 at up to 2.0 GHz [S8]; CV2FS four Cortex-A53 at up to 1 GHz [S13] | half the cores of CV2FS |
| REQ-MEM-001 | LPDDR4/4X at 3200 MT/s, 32-bit [A2] | TDA4VM LPDDR4 at up to 4266 MT/s, 32-bit [S8] | 75% of the data rate |
| REQ-MEM-002 | 2 MB on-chip SRAM [A2] | TDA4VM up to 8 MB on-chip L3 [S8] | a quarter |
| REQ-IF-001 | One 4-lane CSI-2 input, one sensor up to 2.6 MP [S7][A2] | TDA4VM two 4-lane CSI-2 inputs [S8]; CV2FS three CSI-2 ports [S13] | one camera |

## 4. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Detection frame rate | The production device shall run vehicle, pedestrian and cyclist detection at no less than 30 [A3] frames/s on WL-01. | AEB needs a fresh detection every camera frame (MR-001). | PR-001 | chief-architect | Must | >= 30 [A3] frames/s on WL-01 at 125 °C junction, worst-case silicon | Test | Approved |
| REQ-PERF-002 | [Prod] Lane detection frame rate | The production device shall run lane detection at no less than 30 [A3] frames/s on WL-04 concurrently with WL-01. | Lane keeping needs lanes every frame (MR-004). | PR-004 | chief-architect | Must | >= 30 [A3] frames/s on WL-04 while WL-01 runs | Test | Approved |
| REQ-PERF-003 | [Prod] Sign classification rate | The production device shall classify at least 300 [A4] sign crops per second on WL-06 concurrently with WL-01 and WL-04. | Speed assistance reads up to 10 candidates per frame (MR-005). | PR-005 | chief-architect | Must | >= 300 [A4] crops/s on WL-06 while WL-01 and WL-04 run | Test | Approved |
| REQ-PERF-004 | [Prod] Worst-case perception latency | The production device shall deliver the object and lane list of a frame within 50 [A5] ms of the frame's last line at the 99.9th percentile [S11] on WL-03. | The AEB reaction budget needs a bounded worst case, not an average (MR-003). | PR-003 | chief-architect | Must | 99.9th-percentile latency <= 50 [A5] ms over at least 100000 [A6] frames on WL-03 | Test | Approved |
| REQ-PERF-005 | [Prod] Peak CNN compute | The production CNN engine shall provide at least 4 [A2] TOPS of dense INT8 compute. | MVP-scaled: EyeQ6 Lite 5 TOPS [S12], TDA4VM 8 TOPS [S8]; sized for one camera's networks at a 40% [A7] sustained utilisation (MR-001). | PR-001, PR-020 | chief-architect | Must | peak INT8 operations per second >= 4.0 [A2] T (2 operations per MAC) at the nominal clock | Analysis | Approved |
| REQ-PERF-006 | [Prod] Classification throughput | The production device shall run ResNet50-v1.5 at no less than 60 [A8] frames/s on WL-10. | Buyers compare engines on this network; 15 frames/s per TOPS [A8] (MR-020). | PR-020 | chief-architect | Should | >= 60 [A8] frames/s on WL-10, SingleStream | Test | Approved |
| REQ-PERF-007 | [Prod] Image pipeline throughput | The production image pipeline shall process at least 80 [A2] MPixel/s of RAW input with multi-exposure HDR merge on WL-09. | MVP-scaled: CV2FS up to 480 MPixel/s [S13]; one 2048 × 1280 sensor at 30 frames/s needs 78.6 MPixel/s [S7][A3] (MR-006). | PR-006 | chief-architect | Must | >= 80 [A2] MPixel/s with 3 [A9] exposures merged on WL-09 | Test | Approved |
| REQ-PERF-008 | [Prod] CNN engine utilisation | The production CNN engine shall sustain at least 40% [A7] of its peak INT8 compute on WL-01. | The frame-rate rows depend on it; the TDA4VM reaches about 29% on a YOLOX-S-lite network [A7] (MR-020). | PR-020 | chief-architect | Should | sustained / peak >= 0.40 [A7] in the S4 performance model and on silicon | Simulation | Approved |
| REQ-PERF-009 | [Pilot] Pilot forward pass | The pilot tile shall complete the WL-12 layer within 16000 [A10] clock cycles. | Bounds the pilot test time; the pilot carries no speed target beyond this (PR-021). | PR-021 | chief-architect | Should | cycle count <= 16000 [A10] from first input byte to last output byte on WL-12 | Simulation | Approved |
| REQ-PERF-010 | [Prod] Application CPU | The production device shall include two Arm Cortex-A55-class application cores running at no less than 1.2 [A2] GHz. | MVP-scaled: TDA4VM two Cortex-A72 at up to 2.0 GHz [S8], CV2FS four Cortex-A53 at up to 1 GHz [S13]; tracking and post-processing of one camera (MR-001). | PR-001, PR-003 | chief-architect | Must | pass: two cores at >= 1.2 [A2] GHz at worst-case corner | Inspection | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Prod] Production numerics | The production CNN engine shall compute INT8 weights and INT8 activations with per-channel quantisation and 32-bit [A11] accumulators. | INT8 is the precision of WL-01 to WL-11 (ADR-0003) (MR-002). | PR-002 | chief-architect | Must | pass: datapath widths 8 x 8 bits in and 32 [A11] bits accumulated, checked against the golden model | Inspection | Approved |
| REQ-NUM-002 | [Prod] Detection and lane accuracy | The production device shall keep INT8 accuracy at no less than 99% [A12] of the FP32 network on WL-02 and WL-05. | Quantisation must not cost detection or lane quality (MR-002). | PR-002 | chief-architect | Must | mAP and F1 >= 0.99 [A12] x FP32 on WL-02 and WL-05 | Test | Approved |
| REQ-NUM-003 | [Prod] Sign and classification accuracy | The production device shall keep INT8 top-1 accuracy at no less than 99% [A12] of the FP32 network on WL-07 and WL-11. | Speed assistance and benchmark comparisons need full-precision quality (MR-002). | PR-002 | chief-architect | Must | top-1 >= 0.99 [A12] x FP32 on WL-07 and WL-11 | Test | Approved |
| REQ-NUM-004 | [Prod] Night pedestrian recall | The production device shall keep INT8 pedestrian and cyclist recall in darkness at no less than 99% [A12] of the FP32 network on WL-08. | FMVSS No. 127 requires pedestrian AEB in darkness (MR-001). | PR-023 | chief-architect | Must | recall at IoU 0.5 >= 0.99 [A12] x FP32 on WL-08 | Test | Approved |
| REQ-NUM-005 | [Pilot] Pilot numerics | The pilot tile shall compute INT8 weights and activations with 24-bit [A13] accumulators and produce bit-exact results on WL-12. | Proves the production numerics on silicon at small scale (ADR-0003) (MR-008). | PR-021 | chief-architect | Must | pass: 100% [A13] of output words equal the golden model on WL-12 | Test | Approved |
| REQ-NUM-006 | [Prod] Mixed precision | The production CNN engine shall support INT16 activations for layers that fail the INT8 accuracy target. | A fallback when a Tier-1 network misses REQ-NUM-002 (MR-002). | PR-002 | chief-architect | Could | pass: a layer runs with INT16 activations and matches the golden model | Simulation | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] External memory interface | The production device shall provide one 32-bit LPDDR4/LPDDR4X interface at up to 3200 [A2] MT/s with inline ECC. | MVP-scaled: TDA4VM LPDDR4 at up to 4266 MT/s, 32-bit, inline ECC [S8]; 12.8 [A2] GB/s carries one camera's traffic (MR-001, MR-008). | PR-001, PR-008 | chief-architect | Must | pass: 32-bit LPDDR4X at 3200 [A2] MT/s with ECC errors injected and corrected | Test | Approved |
| REQ-MEM-002 | [Prod] On-chip SRAM | The production device shall include at least 2 [A2] MB of on-chip SRAM protected by SECDED ECC. | MVP-scaled: TDA4VM up to 8 MB L3 [S8]; holds activations and a weight cache for one camera (MR-001, MR-008). | PR-001, PR-008 | chief-architect | Must | pass: >= 2 [A2] MB usable SRAM; single-bit errors corrected, double-bit errors flagged | Inspection | Approved |
| REQ-MEM-003 | [Prod] DRAM bandwidth use | The production device shall consume no more than 6.4 [A14] GB/s of LPDDR bandwidth on WL-03. | Half of the peak keeps the 99.9th-percentile latency deterministic (MR-003). | PR-003 | chief-architect | Should | average DRAM traffic <= 6.4 [A14] GB/s on WL-03 | Analysis | Approved |
| REQ-MEM-004 | [Prod] DRAM capacity | The production device shall address at least 2 [A15] GB of external LPDDR4/4X. | Networks, frames and software for one camera (MR-001). | PR-001 | chief-architect | Should | pass: 2 [A15] GB device addressed and tested | Test | Approved |
| REQ-MEM-005 | [Pilot] Pilot buffers | The pilot tile shall hold 96 [A16] bytes of weights and activations in SECDED-protected flip-flop buffers. | Feeds the four MAC lanes and proves ECC on silicon (MR-008, MR-012). | PR-021, PR-022 | chief-architect | Must | pass: 96 [A16] bytes as 12 [A16] (72,64) codewords in the netlist | Inspection | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Worst-case SoC power | The production device shall dissipate no more than 2500 [A17] mW on WL-03 at 125 °C [S2] junction and worst-case silicon. | Sealed, passively cooled windscreen camera (MR-010). | PR-010 | chief-architect | Must | SoC power <= 2500 [A17] mW on WL-03, 125 °C junction, fast-leakage corner | Test | Approved |
| REQ-PWR-002 | [Prod] Typical SoC power | The production device shall dissipate no more than 2000 [A17] mW on WL-03 at 25 °C [A17] and typical silicon. | 4 TOPS at 2.0 W is 2 TOPS/W, the Journey 3's efficiency (MR-019). | PR-011 | chief-architect | Should | SoC power <= 2000 [A17] mW on WL-03 at 25 °C, typical corner | Test | Approved |
| REQ-PWR-003 | [Prod] Idle power | The production device shall dissipate no more than 800 [A18] mW with the pipeline paused and the camera stream stopped. | Camera held ready while the function is off (MR-010). | PR-010 | chief-architect | Should | SoC power <= 800 [A18] mW in D-Idle at 25 °C | Test | Approved |
| REQ-PWR-004 | [Prod] Standby power | The production device shall dissipate no more than 100 [A18] mW in standby with DRAM in self-refresh and the safety island listening for a CAN wake. | Lets the vehicle keep the camera warm without a cold boot (MR-010). | PR-010 | chief-architect | Should | SoC power <= 100 [A18] mW in D-Standby at 25 °C | Test | Approved |
| REQ-PWR-005 | [Pilot] Pilot power | The pilot tile shall dissipate no more than 20 [A19] mW on WL-12 at 25 [A19] MHz. | Keeps the tile within the Tiny Tapeout devkit supply (MR-008). | PR-021 | chief-architect | Could | tile power <= 20 [A19] mW at 25 MHz, 25 °C | Test | Approved |
| REQ-PWR-006 | [Pilot] Pilot clock-stopped power | The pilot tile shall dissipate no more than 1 [A19] mW with its clock stopped. | Separates leakage from switching power at bring-up (MR-008). | PR-021 | chief-architect | Could | tile power <= 1 [A19] mW with the clock stopped, 25 °C | Test | Approved |
| REQ-PWR-007 | [Prod] Standby exit time | The production device shall return from standby to the first valid object list within 150 [A36] ms. | The camera must resume quickly when the vehicle wakes (MR-010). | PR-010 | chief-architect | Should | standby-to-first-list time <= 150 [A36] ms | Test | Approved |
| REQ-PWR-008 | [Prod] Cold boot time | The production device shall deliver its first valid object list within 500 [A36] ms of power-on. | ADAS functions must be available soon after ignition (MR-010, MR-011). | PR-010, PR-012 | chief-architect | Should | power-on-to-first-list time <= 500 [A36] ms, secure boot and self-test included | Test | Approved |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Die area | The production die shall not exceed 25 [A20] mm² on the 16 nm node. | The USD 8 unit cost assumes about 2,400 good dies per wafer (MR-014). | PR-015 | chief-architect | Must | die area <= 25 [A20] mm² in the S4 floorplan and at tapeout | Analysis | Approved |
| REQ-AREA-002 | [Pilot] Tile footprint | The pilot design shall fit a 3x2 configuration of Tiny Tapeout GF180 tiles. | 0.1579 [A21] mm² of cells at 55% [A21] utilisation needs 3x2 tiles of 340 × 160 µm [S9] (ADR-0001) (MR-008). | PR-021 | cad-engineer | Must | pass: hardened macro <= 1020 × 320 µm [S9], 6 [S9] tiles, one slot | Inspection | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Pilot] Pilot clock | The pilot tile shall close timing at no less than 25 [A19] MHz on GF180MCU. | Half the 50 MHz Tiny Tapeout figure, which comes from faster Sky130 cells [A19] (MR-008). | PR-021 | chief-architect | Should | static timing slack >= 0 [A19] ns at 25 MHz, slow corner | Simulation | Approved |
| REQ-CLK-002 | [Prod] Reference clock | The production device shall derive all functional clocks from one external reference of 25 [A22] MHz. | One crystal per camera module (MR-014). | PR-015 | chief-architect | Should | pass: all PLLs lock from a 25 [A22] MHz reference | Test | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] Camera input | The production device shall receive one MIPI CSI-2 camera stream on a 4-lane D-PHY at up to 2.5 [S8] Gbps per lane. | MVP-scaled: TDA4VM two 4-lane inputs [S8], CV2FS three ports [S13]; the AR0233AT uses a 4-lane CSI-2 output [S7] (MR-006). | PR-006 | requirements-engineer | Must | pass: 2048 × 1280 [S7] RAW frames received at 30 [A3] frames/s with no CRC errors over 1 [A6] hour | Test | Approved |
| REQ-IF-002 | [Prod] CAN-FD | The production device shall provide two CAN-FD controllers at up to 5 [A23] Mbit/s in the data phase. | Object list and diagnostics on the vehicle CAN (MR-013). | PR-014 | requirements-engineer | Must | pass: object list sent on CAN-FD at 5 [A23] Mbit/s data phase at frame rate | Test | Approved |
| REQ-IF-003 | [Prod] Ethernet | The production device shall provide one Ethernet MAC at 1 [A23] Gbit/s with an RGMII port to an external automotive PHY. | Object list and calibration traffic on automotive Ethernet (MR-013). | PR-014 | requirements-engineer | Must | pass: object list sent at frame rate over 1000BASE-T1 through an external PHY | Test | Approved |
| REQ-IF-004 | [Prod] Boot flash | The production device shall boot from an external octal-SPI NOR flash at up to 200 [A24] MHz. | Firmware and networks of about 21 [A25] MB load at power-up (MR-011). | PR-012 | requirements-engineer | Must | pass: secure boot from octal-SPI flash at 200 [A24] MHz | Test | Approved |
| REQ-IF-005 | [Prod] Sensor control | The production device shall provide two I2C controllers and eight GPIO pins for sensor control, reset and frame synchronisation. | Configures and synchronises the camera sensor (MR-006). | PR-006 | requirements-engineer | Must | pass: sensor configured over I2C and frame sync toggled per frame | Test | Approved |
| REQ-IF-006 | [Prod] Safety PMIC link | The production device shall provide an SPI port for an external safety PMIC with a question-and-answer watchdog. | The PMIC supervises the SoC's supplies and the safety island (MR-012). | PR-013 | requirements-engineer | Must | pass: watchdog serviced; a missed answer resets the SoC | Test | Approved |
| REQ-IF-007 | [Pilot] Pilot pins | The pilot tile shall use only the Tiny Tapeout GF180 template's 8 input, 8 output and 8 bidirectional pins. | The tile ring offers no other pins [S9] (MR-008). | PR-021 | requirements-engineer | Must | pass: pin map uses 24 [S9] user pins plus clock and reset | Inspection | Approved |

### SAF: functional safety

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SAF-001 | [Prod] Safety goal SG-01 | The production device shall support safety goal SG-01 (no unflagged corrupted or stale object detection) at ASIL B. | AEB depends on the object list (MR-001, MR-008). | PR-008 | chief-architect | Must | pass: safety concept maps SG-01 to the device's safety mechanisms; assessor review | Inspection | Approved |
| REQ-SAF-002 | [Prod] Safety goal SG-02 | The production device shall support safety goal SG-02 (no unflagged corrupted or stale lane output) at ASIL B. | Lane keeping depends on the lane output (MR-004, MR-008). | PR-008 | chief-architect | Must | pass: safety concept maps SG-02 to the device's safety mechanisms | Inspection | Approved |
| REQ-SAF-003 | [Prod] ASIL allocation | The production device shall allocate ASIL B to the camera input, image pipeline, CNN engine, DRAM path, application CPUs and network output of WL-01 and WL-04, and QM to the sign classifier of WL-06. | Freedom from interference between QM and ASIL B parts must be argued (MR-008). | PR-008 | chief-architect | Must | pass: allocation table and dependent-failure analysis in the safety manual | Inspection | Approved |
| REQ-SAF-004 | [Prod] Single-point fault metric | The production device shall reach a single-point fault metric of at least 90% [S1] for SG-01 and SG-02. | ISO 26262-5 target for ASIL B [S1] (MR-008). | PR-008 | chief-architect | Must | FMEDA: SPFM >= 90% [S1] | Analysis | Approved |
| REQ-SAF-005 | [Prod] Latent fault metric | The production device shall reach a latent fault metric of at least 60% [S1] for SG-01 and SG-02. | ISO 26262-5 target for ASIL B [S1] (MR-008). | PR-008 | chief-architect | Must | FMEDA: LFM >= 60% [S1] | Analysis | Approved |
| REQ-SAF-006 | [Prod] Random hardware failure budget | The production device shall contribute no more than 10 [A26] FIT to the PMHF of SG-01 and SG-02. | The item target for ASIL B is 100 FIT [S1]; the SoC takes a tenth [A26] (MR-008). | PR-008 | chief-architect | Must | FMEDA: SoC PMHF contribution <= 10 [A26] FIT | Analysis | Approved |
| REQ-SAF-007 | [Prod] Fault-handling time | The production device shall detect a fault that could violate SG-01 or SG-02 and reach its safe state within 10 [A27] ms. | Must fit inside the item FTTI the Tier-1 gives, assumed 100 [A27] ms (MR-012). | PR-013 | chief-architect | Must | fault injection: detection plus reaction <= 10 [A27] ms for every injected fault class | Test | Approved |
| REQ-SAF-008 | [Prod] Safe state | The production device shall, on a detected fault, stop publishing object and lane lists, mark the last list invalid and assert its error output pin. | A safe state is an operating mode without unreasonable risk; the vehicle falls back to driver control (MR-012). | PR-013 | chief-architect | Must | pass: each injected fault ends with no new list, an invalid flag on the last list and the error pin asserted | Test | Approved |
| REQ-SAF-009 | [Prod] Safety island | The production device shall include a dual-core lockstep safety island of Cortex-R52 class developed to ASIL D systematic capability. | Runs the safety monitor independently of the ASIL B path, as CV2FS and R-Car V4M do [S13][S18] (MR-008). | PR-008 | chief-architect | Must | pass: lockstep comparator and ASIL D certificate of the core IP in the safety manual | Inspection | Approved |
| REQ-SAF-010 | [Prod] CNN datapath protection | The production CNN engine shall detect datapath faults with a lockstep or redundant-execution mechanism of at least 90% [S1] diagnostic coverage. | The engine is the largest ASIL B block; its coverage must match the SPFM target [S1] (MR-008, MR-012). | PR-008, PR-013 | chief-architect | Must | fault injection: >= 90% [S1] of single-point datapath faults detected | Test | Approved |
| REQ-SAF-011 | [Prod] Memory protection | The production device shall protect on-chip SRAM with SECDED ECC and LPDDR4 with inline ECC. | Memory faults dominate random failures in SoCs (MR-008). | PR-008 | chief-architect | Must | pass: injected single-bit errors corrected and double-bit errors flagged in both memories | Test | Approved |
| REQ-SAF-012 | [Prod] Start-up self-test | The production device shall run memory and logic built-in self-test of the ASIL B path within 50 [A28] ms of every power-up. | Detects latent faults before the camera function starts, supporting the LFM (MR-008). | PR-008 | chief-architect | Must | self-test completes in <= 50 [A28] ms and flags every injected stuck-at fault in the tested blocks | Test | Approved |
| REQ-SAF-013 | [Prod] Clock and supply monitors | The production device shall detect loss or out-of-range frequency of each functional clock and out-of-range core supply. | Clock and supply faults are common-cause faults for the ASIL B path (MR-008). | PR-008 | chief-architect | Must | pass: injected clock loss and supply excursion each trigger the safe state | Test | Approved |
| REQ-SAF-014 | [Prod] End-to-end output protection | The production device shall protect each object and lane list with a CRC and a frame counter. | Lets the brake and steering controllers detect corrupted or stale lists (SG-01, SG-02) (MR-012). | PR-013 | chief-architect | Must | pass: corrupted or repeated lists are rejected by the receiver in test | Test | Approved |
| REQ-SAF-015 | [Prod] Mission profile and temperature grade | The production device shall be qualified to AEC-Q100 Grade 2, -40 °C to +105 °C ambient [S2], at junction temperatures up to 125 °C [A29]. | Windscreen cameras of the class use Grade 2 [S13] (MR-009). | PR-009 | chief-architect | Must | pass: AEC-Q100 Grade 2 qualification report, -40 to +105 °C ambient [S2] | Test | Approved |
| REQ-SAF-016 | [Prod] Safety work products | The production device shall be delivered with a safety manual, FMEDA, dependent-failure analysis and the assumptions of use of the SEooC. | Tier-1s integrate the SoC into their ASIL B safety case (MR-008). | PR-008 | chief-architect | Must | pass: work products issued and reviewed by an external assessor | Inspection | Approved |
| REQ-SAF-017 | [Pilot] Pilot lockstep detection | The pilot tile shall flag every injected fault in its lockstep datapath within 2 [A30] clock cycles. | Proves the CNN datapath protection of REQ-SAF-010 on silicon (MR-012). | PR-022 | chief-architect | Must | 100% [A30] of injected datapath faults flagged within 2 [A30] cycles on WL-13 | Test | Approved |
| REQ-SAF-018 | [Pilot] Pilot ECC | The pilot tile shall correct every injected single-bit fault and flag every injected double-bit fault in its buffers. | Proves the SECDED protection of REQ-SAF-011 on silicon (MR-012). | PR-022 | chief-architect | Must | 100% [A30] of single-bit faults corrected and 100% [A30] of double-bit faults flagged on WL-13 | Test | Approved |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Secure boot | The production device shall execute only boot images whose signature verifies against a key anchored in on-chip ROM and one-time-programmable memory. | Vehicle type approval under UN R155 relies on authenticated software [S6] (MR-011). | PR-012 | chief-architect | Must | pass: unsigned and modified images are rejected at every boot stage | Test | Approved |
| REQ-SEC-002 | [Prod] Crypto engines | The production device shall include hardware engines for AES-256, SHA-256 and a true random number generator. | Image decryption, measurement and key generation (MR-011). | PR-012 | chief-architect | Must | pass: engines pass their known-answer tests | Test | Approved |
| REQ-SEC-003 | [Prod] Authenticated update | The production device shall accept firmware and network updates only when signed and newer than a monotonic counter. | Over-the-air updates under UN R156 need anti-rollback [S6] (MR-011). | PR-012 | chief-architect | Must | pass: unsigned and rolled-back updates rejected | Test | Approved |
| REQ-SEC-004 | [Prod] Debug lock | The production device shall disable debug access in production state unless a signed debug token unlocks it. | Debug ports are an attack path (MR-011). | PR-012 | requirements-engineer | Must | pass: debug port closed without a token and open with a valid token | Test | Approved |
| REQ-SEC-005 | [Prod] Cybersecurity process | The production device shall be developed to ISO/SAE 21434 [S5] with a threat analysis and risk assessment and a cybersecurity case. | Tier-1s need the component's cybersecurity case for R155 [S6] (MR-011). | PR-012 | chief-architect | Must | pass: TARA and cybersecurity case issued and reviewed | Inspection | Approved |
| REQ-SEC-006 | [Prod] Crypto agility | The production device shall verify boot signatures in firmware-updatable code on a public-key accelerator, so the signature algorithm can be replaced. | Signature standards may change over a 10 [A31] year supply life (MR-011, MR-016). | PR-012, PR-017 | chief-architect | Should | pass: a second signature scheme verified after a firmware update | Demonstration | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] ONNX compiler | The production toolchain shall compile ONNX exports of the WL-01, WL-04 and WL-06 networks for the CNN engine without hand-written kernels. | The Tier-1 owns its networks (MR-007). | PR-007 | product-manager | Must | pass: all three networks compile and run at INT8 | Demonstration | Approved |
| REQ-SW-002 | [Prod] Quantisation toolkit | The production toolchain shall quantise FP32 ONNX networks to INT8 with per-channel calibration. | Produces the networks that REQ-NUM-002 to REQ-NUM-004 measure (MR-002, MR-007). | PR-002, PR-007 | product-manager | Must | pass: WL-02 and WL-05 networks quantised meet >= 0.99 [A12] x FP32 | Test | Approved |
| REQ-SW-003 | [Prod] Safety software | The production device shall ship a safety-monitor firmware and a software test library for the safety island with their safety manual. | Part of the SEooC package (MR-008). | PR-008 | product-manager | Must | pass: library delivered with its ASIL B safety manual | Inspection | Approved |
| REQ-SW-004 | [Both] Golden model | The device shall have a bit-exact Python golden model of the CNN datapath. | Pilot bit-exactness and production verification both need it (MR-008). | PR-021 | product-manager | Must | pass: RTL and model agree on 100% [A13] of words for WL-12 vectors | Simulation | Approved |
| REQ-SW-005 | [Prod] Benchmark submission | The production device shall be submitted to MLPerf Inference or MLPerf Automotive in its first year after SOP. | Sourcing teams compare published results (MR-018). | PR-019 | product-manager | Could | pass: one published result | Inspection | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] Debug port | The production device shall provide IEEE 1149.1 boundary scan and an Arm CoreSight debug port behind the debug lock of REQ-SEC-004. | Board test and software bring-up (MR-008). | PR-012 | requirements-engineer | Should | pass: boundary scan and CPU halt work with a valid debug token | Test | Approved |
| REQ-DBG-002 | [Pilot] Pilot status read-out | The pilot tile shall report its error flags and a cycle counter on its output pins in a status mode. | Bring-up without a debug port (MR-012). | PR-022 | requirements-engineer | Must | pass: flags and counter read back after each WL-13 injection | Test | Approved |

### REL: reliability

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] ESD robustness | The production device shall withstand at least 2000 [S3] V human-body-model ESD on every pin. | AEC-Q100-002 class used by automotive parts [S3] (MR-009). | PR-009 | requirements-engineer | Must | HBM >= 2000 [S3] V per AEC-Q100-002 | Test | Approved |
| REQ-REL-002 | [Prod] CDM robustness | The production device shall withstand at least 500 [S3] V charged-device-model ESD on every pin and 750 [S3] V on corner pins. | AEC-Q100-011 levels used by automotive parts [S3] (MR-009). | PR-009 | requirements-engineer | Must | CDM >= 500 [S3] V, corner pins >= 750 [S3] V | Test | Approved |
| REQ-REL-003 | [Prod] Operating life | The production device shall meet its specification over 15 [A32] years and 10000 [A32] operating hours of the camera mission profile. | Vehicle life of the platforms in market sizing (MR-009, MR-016). | PR-009 | requirements-engineer | Must | reliability analysis of the mission profile: lifetime >= 10000 [A32] hours at the Grade 2 profile | Analysis | Approved |
| REQ-REL-004 | [Prod] Supply longevity | The production device shall be available for at least 10 [A31] years from SOP. | Service parts for the platform life (MR-016). | PR-017 | requirements-engineer | Should | pass: longevity commitment in the product change notice policy | Inspection | Approved |
| REQ-REL-005 | [Prod] Heavy-truck profile | The production device shall be qualified for a heavy-truck camera mission profile with the same part number. | One part for car and truck cameras (MR-017). | PR-018 | requirements-engineer | Could | pass: truck profile covered by the qualification report | Analysis | Approved |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] Package size | The production device shall use an FCBGA package of at most 15 [A33] mm × 15 [A33] mm. | Small camera module; CV2FS uses 14 × 14 mm [S13] (MR-015). | PR-016 | requirements-engineer | Should | package body <= 15 x 15 [A33] mm | Inspection | Approved |
| REQ-PKG-002 | [Pilot] Pilot package | The pilot tile shall be delivered on the Tiny Tapeout GF180 devkit's chip-on-board carrier. | The shuttle packages all designs together (MR-008). | PR-021 | cad-engineer | Must | pass: devkit received with the TTGF27a chip | Inspection | Approved |

### PROC: process and manufacturing

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Prod] Production node | The production device shall be built on a 16 nm FinFET process with an automotive qualification flow (ADR-0002). | Same node class as the TDA4 family [S8]; mask set USD 1.8 M [S19] (MR-014). | PR-015 | chief-architect | Must | pass: foundry automotive process selected in ADR-0002 | Inspection | Approved |
| REQ-PROC-002 | [Prod] Unit cost | The production device shall reach a unit cost of no more than 8 [A34] USD at 400000 [A34] units a year. | Supports a USD 20 ASP with a USD 12 margin (MR-014). | PR-015 | chief-architect | Must | cost model: die, package, test and royalty <= 8 [A34] USD | Analysis | Approved |
| REQ-PROC-003 | [Pilot] Pilot process | The pilot tile shall be built on GF180MCU through Tiny Tapeout TTGF27a with TTGF27b as the backup run. | Open-PDK pilot at open-shuttle cost (ADR-0001) [S10] (MR-008). | PR-021 | cad-engineer | Must | pass: design accepted by the TTGF27a or TTGF27b precheck | Inspection | Approved |
| REQ-PROC-004 | [Pilot] Pilot flow | The pilot tile shall be hardened with the open-source flow and reach GDS by 2027-03-31 [A35]. | Leaves about a month before the TTGF27a deadline [S10] (MR-008). | PR-021 | cad-engineer | Should | pass: GDS passes precheck on or before 2027-03-31 [A35] | Demonstration | Approved |

## 5. Detail files

- `ppa-budget.md` splits REQ-PWR-001 to REQ-PWR-005, REQ-AREA-001, REQ-AREA-002, REQ-MEM-002, REQ-MEM-003 and REQ-PERF-004 into block budgets.
- `power-states.md` details REQ-PWR-001 to REQ-PWR-005, REQ-SAF-008 and REQ-SAF-012.
- `interfaces.md` details REQ-IF-001 to REQ-IF-007, REQ-MEM-001 and REQ-DBG-001.
- `target-spec-sheet.md` repeats the headline numbers.

## 6. Change control

After G2 this file is frozen with `docs/product-research/**`. A change needs a user-approved ECO (`npu-state eco open --path docs/product-research/requirements/srs.md --reason "<why>"`), changed rows go back to `Proposed`, withdrawn rows move to section 7 with the ECO ID, and dependent files change under the same ECO.

## 7. Withdrawn requirements

None.

## Sources

- [S1] Texas Instruments, SLOA294A "Understanding Functional Safety FIT Base Failure Rate Estimates per IEC 62380 and SN 29500", June 2020 – April 2024, read 2026-12-14: ISO 26262-5 hardware metrics: ASIL B SPFM ≥ 90%, LFM ≥ 60%, PMHF ≤ 100 FIT; ASIL C 97%, 80%, 100 FIT; ASIL D 99%, 90%, 10 FIT. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S2] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 2 is -40 °C to 105 °C ambient; Grade 1 is -40 °C to 125 °C. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
- [S3] Texas Instruments, AWR1843 datasheet (SWRS222D), section 7.2 ESD ratings, read 2026-12-14: HBM ±2000 V per AEC Q100-002; CDM ±500 V, corner pins ±750 V per AEC Q100-011. https://ti.com/document-viewer/AWR1843/datasheet/GUID-FC5B03D8-768F-469D-AC52-98F5B69B02B9
- [S4] ISO, ISO 26262-11:2018 "Road vehicles — Functional safety — Part 11: Guidelines on application of ISO 26262 to semiconductors", published 2018-12-17, read 2026-12-14. https://www.iso.org/standard/69604.html
- [S5] ISO, ISO/SAE 21434:2021 "Road vehicles — Cybersecurity engineering", published 2021-08-31, read 2026-12-14. https://www.iso.org/standard/70918.html
- [S6] UK Vehicle Certification Agency, "Cyber Security and Software Updating", read 2026-12-14: UN R155 and R156 application dates in the EU; R155 maps to ISO 21434, R156 to ISO 24089. https://www.vehicle-certification-agency.gov.uk/connected-and-automated-vehicles/cyber-security-and-software-updating/
- [S7] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280, 2.6 MP, 4-lane MIPI CSI-2, more than 140 dB HDR. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S8] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: 8 TOPS (8b); two Cortex-A72 up to 2.0 GHz; two CSI-2 4-lane RX at 2.5 Gbps per lane; LPDDR4 up to 4266 MT/s, 32-bit, inline ECC; up to 8 MB L3; 16 nm FinFET. https://www.ti.com/product/TDA4VM-Q1
- [S9] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14: tile about 340 × 160 µm; 3x2 is a valid configuration; 8 input, 8 output and 8 bidirectional pins. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S10] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned for April 2027, TTGF27b for July 2027. https://www.tinytapeout.com/runs
- [S11] MLCommons, MLPerf Automotive benchmark page (v0.5), read 2026-12-14: reports the 99.9th-percentile latency. https://mlcommons.org/benchmarks/mlperf-automotive/
- [S12] Mobileye, EyeQ chip page, read 2026-12-14: EyeQ 6 Lite 5 DL TOPS (int8). https://www.mobileye.com/technology/eyeq-chip/
- [S13] Ambarella, CV2FS product brief, November 2022, read 2026-12-14: four Cortex-A53 up to 1 GHz; Cortex-R52 dual-core lockstep; ISP up to 480 MPixel/s; three CSI-2 ports; AEC-Q100 Grade 2; 14 × 14 mm. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S18] Renesas, 4th-generation R-Car press release, 2024-09-24, read 2026-12-14: R-Car V4M with up to three lockstep Cortex-R52 for ASIL D real-time operation. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S19] Silicon Analysts, wafer pricing by node, last updated Aug 2026, read 2026-12-14: TSMC 16 nm mask set USD 1.8 M, wafer USD 5,500. https://siliconanalysts.com/data/wafer-pricing

## Assumptions

- [A1] Safety goals SG-01 and SG-02 and their ASIL B rating are assumptions of use for the SEooC, taken from the front-camera class (EyeQ6 Lite ASIL-B, CV2FS ASIL C in `competitors.md`) and the workload catalogue's ASIL context; a Tier-1 hazard analysis replaces them.
- [A2] MVP scale from the MRD (version 1.0): 4 TOPS INT8, at least 80 MPixel/s ISP, two Cortex-A55-class cores at 1.2 GHz, LPDDR4/4X at 3200 MT/s (32 bits ÷ 8 × 3200 MT/s = 12.8 GB/s), 2 MB SRAM, one 4-lane CSI-2 camera.
- [A3] 30 frames/s camera rate from the workload catalogue (WL-01, WL-04, WL-09).
- [A4] 300 sign crops per second from WL-06.
- [A5] 50 ms worst-case perception latency from WL-03.
- [A6] Test lengths: 100,000 frames (about 56 minutes at 30 frames/s) gives at least 100 samples beyond the 99.9th percentile; the camera link soak test runs 1 hour.
- [A7] Sustained utilisation of 40% from the workload catalogue's sizing check; the TDA4VM's derived 29% on YOLOX-S-lite is in `benchmarks.md` (BM-03).
- [A8] 60 frames/s on ResNet50-v1.5 (WL-10, version 0.2), 15 frames/s per TOPS.
- [A9] Up to 3 exposures merged for HDR, from the workload catalogue (WL-09).
- [A10] Pilot cycle budget of 16,000 cycles: 224 bytes of weights and biases and 768 bytes of input at one byte per cycle, 42,336 MACs on four lanes (10,584 cycles) and 1,568 bytes of output, about 13,144 cycles, plus about 20% margin (ppa-budget.md, pilot latency tree).
- [A11] 32-bit production accumulators: enough for 3 × 3 × 512 channel dot products of INT8 values without overflow; a common INT8 engine width; S4 confirms (ADR-0003).
- [A12] Accuracy within 1% of FP32 from the workload catalogue (assumption A4 there).
- [A13] 24-bit pilot accumulators: enough for the pilot layer's 27-term dot products of INT8 values; bit-exactness means 100% of words match.
- [A14] DRAM bandwidth cap of 6.4 GB/s: half of the 12.8 GB/s peak [A2], leaving headroom for refresh and arbitration so the latency tail stays bounded; the PPA budget splits it.
- [A15] 2 GB of LPDDR4/4X: networks of about 21 MB, frame buffers and the Linux or RTOS image with margin; product team estimate.
- [A16] Pilot buffers: 96 bytes as 12 SECDED (72,64) codewords, from the NRE model's die-size estimate.
- [A17] Power: 2500 mW worst case at 125 °C junction (the MRD's MVP power class) and 2000 mW typical at 25 °C (2 TOPS/W at 4 TOPS); chief-architect targets until the S4 power model.
- [A18] Idle 800 mW and standby 100 mW: chief-architect targets from the PPA budget's idle and standby trees.
- [A19] Pilot clock 25 MHz and power 20 mW: half the Tiny Tapeout "at least 50 MHz" figure because GF180 cells are slower than Sky130's; power estimated for about 14,400 gate equivalents at 25 MHz.
- [A20] Die area 25 mm²: the NRE model's unit cost uses about 2,400 good dies per 300 mm wafer at this size.
- [A21] Pilot cell area 0.1579 mm² and 55% utilisation from the NRE model's die-size estimate and tile fit.
- [A22] 25 MHz reference crystal: a common automotive camera reference; S4 confirms with the PLL and CSI-2 PHY IP.
- [A23] CAN-FD data phase up to 5 Mbit/s and Ethernet at 1 Gbit/s: the rates the requirements engineer sets for an object list at 30 frames/s with diagnostics; S4 sizes the payload.
- [A24] Octal-SPI flash at 200 MHz: a common automotive NOR flash interface rate; S4 confirms with the boot-time budget.
- [A25] Firmware and networks of about 21 MB: the three networks' INT8 weights from the workload catalogue's sizing check plus firmware.
- [A26] SoC PMHF contribution of 10 FIT: a tenth of the 100 FIT ASIL B item target [S1], leaving the rest to the sensor, PMIC, board and actuators; to be agreed with the Tier-1.
- [A27] Fault-handling time 10 ms inside an assumed 100 ms item FTTI; the Tier-1's hazard analysis provides the real FTTI (PRD OI-01).
- [A28] Start-up self-test within 50 ms: fits the cold-boot latency tree in the PPA budget.
- [A29] Junction temperature up to 125 °C at a 105 °C ambient [S2]: 20 °C of rise inside a sealed camera at 2.5 W, to be confirmed by the package thermal model in S4.
- [A30] Pilot fault-injection pass criteria: every injected fault flagged within 2 cycles (lockstep comparator plus a registered error flag), every single-bit buffer fault corrected and every double-bit fault flagged.
- [A31] Ten-year supply life from the PRD (assumption A10 there).
- [A32] Mission profile of 15 years and 10,000 operating hours: a passenger-car camera profile the chief architect assumes until a Tier-1 provides one.
- [A33] Package of at most 15 × 15 mm from the PRD (assumption A9 there).
- [A34] Unit cost of USD 8 at about 400,000 units a year, the year-3 SOM volume in market sizing (about 444,000 chips a year).
- [A35] GDS-ready date 2027-03-31 from the NRE model and ADR-0001.
- [A36] Standby exit within 150 ms and cold boot within 500 ms: chief-architect targets so the functions are available about half a second after ignition; the PPA budget's latency trees split them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft from the PRD: 79 requirements across PERF, NUM, MEM, PWR, AREA, CLK, IF, SAF, SEC, SW, DBG, REL, PKG and PROC; safety goals SG-01 and SG-02 |
| 0.2 | 2026-12-14 | requirements-engineer | Added REQ-PWR-006 (pilot clock-stopped power), REQ-PWR-007 (standby exit) and REQ-PWR-008 (cold boot) for the PPA budget's trees; 82 requirements |
| 0.3 | 2026-12-14 | requirements-engineer | Rows set to Approved after the chief architect's review with the PPA budget and target spec sheet; trace matrix clean |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
