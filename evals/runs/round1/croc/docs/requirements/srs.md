# System requirements specification: Finch teaching SoC

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md` r2, `docs/business/workload-catalogue.md` r2

## 1. Scope and profiles

- **Production** (`[Prod]`): the released Finch platform (RTL, flow, software) reused by every course round.
- **Pilot** (`[Pilot]`): the first student chip on a 2 mm² [A1] IHP SG13G2 seat (ADR-0001). Course-round chips reuse its die class.
- **Both** (`[Both]`): requirements that bind the platform RTL and every chip built from it.
- Areas used: PERF, CLK, AREA, MEM, IF, SW, DBG, PWR, SEC, PKG, REL, PROC. `NUM` is dropped: there are no numeric formats beyond the RV32 integer ISA (requirements skill, "Other SoCs").

## 2. Conventions

- IDs `REQ-<AREA>-NNN`; one `shall` per row; numbers tagged; use-case conditions come from `WL-` IDs.
- There is no area for design-source qualities (readability, flow runtime); they are placed under PROC (design source and flow).

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Both] CoreMark efficiency | The SoC shall run CoreMark from on-chip SRAM at no less than 2.0 [A2] CoreMark/MHz. | Known speed for C benchmarks (MR-010). | PR-011 | chief-architect | Should | >= 2.0 CoreMark/MHz [A2] in RTL simulation and on silicon | Simulation | Frozen |
| REQ-PERF-002 | [Both] Interrupt latency | The SoC shall start the timer interrupt handler no more than 20 [A3] cycles after the timer event. | Real-time lab exercises (MR-005). | PR-012 | chief-architect | Should | latency <= 20 cycles [A3] | Simulation | Frozen |
| REQ-PERF-003 | [Pilot] Boot to UART | The first chip shall print the first UART character of WL-01 within 10 [A4] ms of reset release. | First silicon must boot software (MR-001). | PR-001 | chief-architect | Must | <= 10 ms [A4] measured on the bench | Test | Frozen |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Both] System clock | The SoC shall meet timing at a system clock of at least 50 [A5] MHz in the typical corner at 1.2 V [S1]. | Comfortable for labs, safe for an open flow and pads (MR-001). | PR-011 | chief-architect | Must | setup slack >= 0 at 50 MHz [A5], typical corner | Analysis | Frozen |
| REQ-CLK-002 | [Both] Clock and reset source | The SoC shall run from one external clock input and one active-low reset input with no on-chip PLL. | Readability and pad budget (MR-002). | PR-006 | chief-architect | Must | pass: single clock and reset pins in interfaces.md | Inspection | Frozen |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Pilot] Die area | The first chip shall occupy no more than 2.0 [A1] mm² including the pad ring. | IHP open-source seat limit (MR-007). | PR-008 | chief-architect | Must | die area <= 2.0 mm² [A1] in the final GDS | Inspection | Frozen |
| REQ-AREA-002 | [Both] Student area | The SoC shall reserve at least 25% [A6] of the core area for student designs. | Clear extension area (MR-006). | PR-007 | chief-architect | Must | reserved area >= 25% [A6] of the core area in the floorplan | Inspection | Frozen |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Both] On-chip SRAM | The SoC shall provide 8 [A7] KiB of SRAM as 2 [A7] banks of 1024 words by 32 bits, both reachable by instruction and data accesses. | Holds WL-01 and the 8 KiB CoreMark build; two banks let fetch and data proceed in parallel (MR-001, MR-010). | PR-001, PR-011 | chief-architect | Must | capacity = 8 KiB [A7] in 2 banks; pass on a march test | Test | Frozen |
| REQ-MEM-002 | [Both] No external memory | The SoC shall run all workloads from on-chip SRAM without an external memory interface. | Pad budget and readability (MR-002, MR-007). | PR-008 | chief-architect | Should | pass: no external memory pins in interfaces.md | Inspection | Frozen |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Both] On-chip bus | The SoC shall connect core, SRAM, peripherals, debug module and student area over the OpenHW OBI protocol [A8]. | Simple standard bus native to the reused core (MR-005). | PR-006 | requirements-engineer | Must | pass: every manager and subordinate port is OBI | Inspection | Frozen |
| REQ-IF-002 | [Both] UART | The SoC shall provide one UART with TX and RX at up to 115200 [A9] baud. | Serial port for console output (MR-005). | PR-006 | requirements-engineer | Must | pass: WL-01 prints at 115200 baud [A9] | Simulation | Frozen |
| REQ-IF-003 | [Both] GPIO | The SoC shall provide 16 [A10] general-purpose IO pins with per-pin direction control. | Lab exercises (MR-005). | PR-006 | requirements-engineer | Must | pass: each of 16 [A10] pins toggles as input and output | Simulation | Frozen |
| REQ-IF-004 | [Both] Timer | The SoC shall provide a 64-bit [A11] RISC-V machine timer with a compare interrupt. | Timer interrupts for WL-03 (MR-005). | PR-006, PR-012 | requirements-engineer | Must | pass: compare interrupt fires at the programmed count | Simulation | Frozen |
| REQ-IF-005 | [Both] Student-area ports | The SoC shall give the student area one OBI manager port, one OBI subordinate port, one interrupt line and 4 [A12] dedicated IO pads. | Accelerators and student blocks (MR-006, MR-014). | PR-007, PR-013 | requirements-engineer | Must | pass: an accelerator test block uses all ports | Simulation | Frozen |
| REQ-IF-006 | [Pilot] Pad budget | The first chip shall use no more than 32 [A13] signal pads and 16 [A13] power pads in a 48-pin [A13] package. | Small-die pad limit (MR-007). | PR-008 | requirements-engineer | Must | pass: pad list in interfaces.md within 48 [A13] | Inspection | Frozen |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] Debug port | The SoC shall provide RISC-V external debug through a JTAG debug transport module. | Program load and bench debug (MR-009). | PR-010 | requirements-engineer | Must | pass: halt, step, memory read and write work from the host debugger | Demonstration | Frozen |
| REQ-DBG-002 | [Both] Program load | The SoC shall load programs into SRAM over the debug port and start them without a boot ROM. | Readability; no ROM content to maintain (MR-001, MR-002). | PR-001 | requirements-engineer | Must | pass: WL-01 loads and runs over JTAG | Simulation | Frozen |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] Bare-metal kit | The software kit shall build C programs with the open RISC-V GCC toolchain, a linker script for the SRAM map and UART, GPIO and timer drivers. | Students write software for the chip (MR-001, MR-005). | PR-001, PR-006 | product-manager | Must | pass: WL-01, WL-02 and WL-03 build and run in simulation | Demonstration | Frozen |
| REQ-SW-002 | [Prod] Host debugger setup | The software kit shall include an open debugger configuration for the debug port. | Bench debug (MR-009). | PR-010 | product-manager | Should | pass: debugger connects and halts the core in simulation | Demonstration | Frozen |
| REQ-SW-003 | [Prod] Licences | All RTL, scripts and software shall carry OSI-approved open-source licences. | Brief constraint (MR-012). | PR-014 | product-manager | Must | pass: licence scan finds no file without an OSI licence | Inspection | Frozen |
| REQ-SW-004 | [Prod] Course material | The project shall publish lab exercises for flow, software and student-area integration. | Course adoption (MR-013). | PR-015 | product-manager | Could | pass: 3 [A14] exercises completed by a test student alone | Demonstration | Frozen |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Pilot] Chip power | The first chip shall draw no more than 25 [A15] mW in total from its 1.2 V [S1] core and 3.3 V [S1] IO supplies while running WL-02 at 50 [A5] MHz. | Bench supply and board simplicity (MR-007). | PR-008 | chief-architect | Should | total power <= 25 mW [A15] | Test | Frozen |
| REQ-PWR-002 | [Both] Sleep on WFI | The SoC shall gate the core clock while the core waits for an interrupt (power-states.md). | Lab exercise on low-power modes (MR-005). | PR-012 | chief-architect | Could | pass: core clock gated during WFI in simulation | Simulation | Frozen |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Both] Open debug by design | The SoC shall keep its debug port permanently unlocked and implement no secure boot. | Teaching chip; security is a non-goal (PRD section 3) (MR-009). | PR-010 | chief-architect | Could | pass: debug access works from reset with no unlock step | Inspection | Frozen |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Pilot] Package | The first chip shall be packaged in a low-cost 48-pin [A13] standard package. | Brief constraint (MR-007). | PR-008 | requirements-engineer | Must | pass: bond plan fits a 48-pin [A13] package | Inspection | Frozen |

### REL: reliability

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Pilot] Lab conditions | The first chip shall be characterised at laboratory ambient of 25 [A16] °C only. | Teaching chip, not a product (MR-001). | PR-002 | requirements-engineer | Could | pass: bring-up report states the ambient | Inspection | Frozen |

### PROC: process, design source and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Process | The first chip shall be built on IHP SG13G2 0.13 µm [S1] with its open PDK (ADR-0001). | Open PDK with low-cost shuttles (MR-003). | PR-004 | cad-engineer | Must | pass: the flow uses only the ihp-sg13g2 PDK and passes the run's precheck | Inspection | Frozen |
| REQ-PROC-002 | [Prod] Open tools only | The flow shall use only open EDA tools from RTL to GDS. | Brief constraint (MR-003). | PR-004 | cad-engineer | Must | pass: tool list in the container recipe is open source | Inspection | Frozen |
| REQ-PROC-003 | [Prod] Laptop flow runtime | The flow shall finish synthesis to signed-off GDS within 60 [A17] minutes on the reference laptop. | Reproducible in a lab session (MR-004). | PR-005 | cad-engineer | Must | runtime <= 60 min [A17] on WL-04 | Test | Frozen |
| REQ-PROC-004 | [Prod] RTL size | The SoC's own RTL, excluding the third-party core, shall not exceed 5000 [A18] lines. | Readability (MR-002). | PR-003 | chief-architect | Must | lines <= 5000 [A18] by a line count | Inspection | Frozen |
| REQ-PROC-005 | [Prod] Reused IP | The SoC shall reuse an existing open RV32IMC core with a two-stage pipeline [S2] and existing open UART, GPIO, timer and debug IP. | Brief constraint; two students in a few weeks (MR-005, MR-008). | PR-006, PR-009 | chief-architect | Must | pass: every listed block comes from an existing open repository | Inspection | Frozen |

## 4. Sizing used by REQ-MEM-001, REQ-AREA-001 and REQ-IF-006

- Die of 1.4 mm by 1.4 mm = 1.96 mm² [A1], inside the 2 mm² seat. A pad ring of IO cells about 80 µm wide and 180 µm deep with 180 µm corners [A19] leaves 1040 µm per side, about 12 pads per side, 48 pads in all [A13], and a core of about 1.04 mm by 1.04 mm, 1.08 mm² [A19].
- SRAM at about 5 µm² per bit with periphery [A7]: 8 KiB is about 0.33 mm², a third of the core; 16 KiB would leave no room for the 25% [A6] student area, so 8 KiB is the largest size that keeps it.
- The reused core is about 26.6 kGE [S2]; at about 5 µm² per gate equivalent and 70% utilisation [A19] that is about 0.19 mm².

## 5. Change control

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD 0.1 | none |
| 1.0 | 2026-12-14 | Accepted by chief-architect; rows set to Frozen before the G2 record | none |

## 6. Withdrawn requirements

None yet.

## Sources

- [S1] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14): SG13G2 0.13 µm, 1.2 V logic and 3.3 V thick oxide.
- [S2] OpenHW Group, CVE2 (CV32E20) README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14): RV32IMC two-stage "small" configuration, 26.60 kGE, 2.47 CoreMark/MHz.

## Assumptions

- [A1] Seat limit of 2 mm² from the NRE model; die 1.4 mm by 1.4 mm.
- [A2] CoreMark target from WL-02 (2.47 for the core alone [S2], minus SRAM wait states).
- [A3] Latency from WL-03.
- [A4] Boot time from WL-01.
- [A5] 50 MHz typical-corner target: well below what a two-stage core reaches at 0.13 µm, leaving slack for an untuned open flow and pads; chief-architect, Medium confidence.
- [A6] At least 25% of the core area for students; chief-architect.
- [A7] 8 KiB SRAM in two 1024 by 32 banks; about 5 µm² per bit with periphery at 0.13 µm; IHP SRAM macro sizes were not confirmed in this run `[unverified]`.
- [A8] OBI is the native bus of the reused core family; the core README describes OBI compatibility as planned [S2].
- [A9] 115200 baud, the usual console rate.
- [A10] 16 GPIO pins from the pad budget (section 4).
- [A11] 64-bit machine timer per the RISC-V privileged architecture.
- [A12] 4 dedicated student IO pads from the pad budget.
- [A13] 48 pads: 16 power and ground, 32 signal; 48-pin package.
- [A14] Three exercises, from the PRD.
- [A15] 25 mW total: about 9 mW core logic, 5 mW SRAM, 8 mW IO at 50 MHz (ppa-budget.md); Low confidence.
- [A16] 25 °C laboratory ambient.
- [A17] Runtime target from WL-04.
- [A18] Line budget from WL-05.
- [A19] IO cell, corner, gate-equivalent area and utilisation estimates for a 0.13 µm open PDK; not read from the PDK in this run; Low confidence.
