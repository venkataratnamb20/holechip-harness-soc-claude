# System requirements specification: Finch open teaching SoC

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)

## 1. Scope and profiles

- `[Pilot]`: the shuttle chip, which is the product (no production track). `NUM` does not apply (no reduced number formats); the core ISA sits under PERF.

## 2. Conventions

- One `shall` per row; numbers carry `[S#]` or `[A#]`.

## 3. Requirements

### PERF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Pilot] Core ISA | The chip shall use a 32-bit RISC-V core implementing RV32IMC from existing open IP. | Reuse open IP; CoreMark target (MR-007, MR-009). | PR-008, PR-010 | chief-architect | Must | pass: ISA tests for RV32IMC pass in simulation | Simulation | Frozen |
| REQ-PERF-002 | [Pilot] CoreMark | The chip shall reach at least 2.0 [A1] CoreMark/MHz. | Useful firmware speed (MR-009). | PR-010 | chief-architect | Should | >= 2.0 [A1] CoreMark/MHz on silicon | Test | Frozen |
| REQ-PERF-003 | [Pilot] Boot | The chip shall run a program loaded through the debug port and print its first serial character. | First-chip success criterion (MR-006). | PR-007 | chief-architect | Must | pass: output matches RTL simulation | Test | Frozen |

### CLK

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Pilot] System clock | The chip shall run at a system clock of at least 50 [A2] MHz at the typical corner. | Lab exercises (MR-009). | PR-010 | chief-architect | Must | >= 50 [A2] MHz, setup slack >= 0 at the typical corner | Test | Frozen |
| REQ-CLK-002 | [Pilot] Clock domains | The chip shall use one system clock domain plus the JTAG test clock domain. | Readability (MR-001). | PR-001, PR-008 | chief-architect | Should | pass: clock-domain report lists exactly two domains | Analysis | Frozen |

### MEM

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Pilot] SRAM | The chip shall provide 8 [A3] KiB of SRAM in 2 [A3] banks of open-PDK macros. | Program and data for course software (MR-006). | PR-007, PR-008 | chief-architect | Must | = 8 [A3] KiB by inspection of the netlist | Inspection | Frozen |

### AREA

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Pilot] Die | The die shall not exceed 2.25 [A4] mm² including the pad ring. | Shuttle small-die offer (MR-004). | PR-005 | chief-architect | Must | <= 2.25 [A4] mm² in the GDS | Inspection | Frozen |
| REQ-AREA-002 | [Pilot] User area | The chip shall reserve at least 25% [A5] of the core area as a user area with a bus port. | Student designs (MR-008). | PR-009 | chief-architect | Must | >= 25% [A5] of core area in the floorplan | Inspection | Frozen |
| REQ-AREA-003 | [Pilot] Logic size | The SoC logic outside the user area shall not exceed 55 [A6] kGE. | Fits the die and stays readable (MR-001, MR-004). | PR-001, PR-005 | chief-architect | Should | <= 55 [A6] kGE after synthesis | Analysis | Frozen |

### PWR

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Pilot] Active power | The chip shall draw no more than 20 [A7] mW at 50 [A2] MHz running CoreMark. | Simple lab-board supply (MR-010). | PR-011 | chief-architect | Should | <= 20 [A7] mW measured on the lab board | Test | Frozen |
| REQ-PWR-002 | [Pilot] Power states | The chip shall implement the states in docs/requirements/power-states.md. | Lab bring-up and idle (MR-006). | PR-007 | chief-architect | Could | pass: each state reached on silicon | Test | Frozen |

### IF

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Pilot] On-chip bus | The chip shall connect core, memories, peripherals and user area over an OBI bus with 32 [A8] bit data and 32 [A8] bit addresses. | Simple standard bus (MR-007). | PR-008 | requirements-engineer | Must | pass: bus protocol checker clean in simulation | Simulation | Frozen |
| REQ-IF-002 | [Pilot] Serial port | The chip shall provide 1 [A9] UART for the console. | Console role (MR-007). | PR-007, PR-008 | requirements-engineer | Must | pass: 115200 [A9] baud echo test on silicon | Test | Frozen |
| REQ-IF-003 | [Pilot] GPIO | The chip shall provide 16 [A10] GPIO pins. | LEDs, switches and student signals (MR-007). | PR-008 | requirements-engineer | Must | pass: each pin toggles and reads on silicon | Test | Frozen |
| REQ-IF-004 | [Pilot] Timer | The chip shall provide 1 [A11] timer with an interrupt to the core. | Timekeeping role (MR-007). | PR-008 | requirements-engineer | Must | pass: timer interrupt in simulation | Simulation | Frozen |
| REQ-IF-005 | [Pilot] User-area port | The chip shall give the user area one bus manager and one bus subordinate port. | Student designs (MR-008). | PR-009 | requirements-engineer | Must | pass: user-area test block reads and writes SRAM in simulation | Simulation | Frozen |
| REQ-IF-006 | [Pilot] Pad count | The chip shall use no more than 40 [A12] pads including supplies. | Small-die offer and low-cost package (MR-004, MR-010). | PR-005, PR-011 | requirements-engineer | Should | <= 40 [A12] pads in the pad ring | Inspection | Frozen |

### DBG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Pilot] Debug | The chip shall provide a JTAG port to a RISC-V debug module that can load and run programs. | Program loading and debug (MR-006, MR-007). | PR-007, PR-008 | requirements-engineer | Must | pass: program loads over JTAG on silicon | Test | Frozen |

### PROC

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] PDK | The chip shall be built in the open IHP SG13G2 130 nm PDK. | Open PDK on a low-cost shuttle (MR-004, ADR-0001). | PR-005 | cad-engineer | Must | pass: shuttle precheck accepts the GDS | Inspection | Frozen |
| REQ-PROC-002 | [Pilot] Open tools | The flow shall use only open-source tools for synthesis, place-and-route and layout. | Open flow (MR-002, MR-003). | PR-003, PR-004 | cad-engineer | Must | pass: flow manifest lists only open-source tools | Inspection | Frozen |

### PKG

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Pilot] Package | The chip shall fit a standard QFN package of no more than 48 [A13] pins. | Low-cost package (MR-010). | PR-011 | requirements-engineer | Should | <= 48 [A13] pins in the package drawing | Inspection | Frozen |

### REL

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Pilot] Lab conditions | The chip shall be characterised at laboratory ambient temperature only. | Teaching chip, not a qualified product (MR-010). | PR-011 | requirements-engineer | Could | pass: report states the ambient temperature | Inspection | Frozen |

### SW

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Pilot] Licences | All RTL, scripts and software shall carry open-source licences. | Openness (MR-003). | PR-004 | product-manager | Must | pass: licence audit | Inspection | Frozen |
| REQ-SW-002 | [Pilot] RTL size | The SoC-level RTL shall stay within 5000 [A14] lines. | Readability (MR-001). | PR-001 | product-manager | Must | <= 5000 [A14] lines | Inspection | Frozen |
| REQ-SW-003 | [Pilot] Flow scripts | The flow scripts shall stay within 1500 [A15] lines. | Readability (MR-001). | PR-002 | product-manager | Must | <= 1500 [A15] lines | Inspection | Frozen |
| REQ-SW-004 | [Pilot] Flow runtime | The flow shall finish RTL to GDS within 1 [A16] hour in a container on a 4-core [A16] laptop. | Laptop flow (MR-002). | PR-003 | product-manager | Must | <= 1 [A16] hour wall-clock | Test | Frozen |
| REQ-SW-005 | [Pilot] Software kit | The release shall include a hello-world program, linker script and build files for an open RISC-V GCC toolchain. | Boot software (MR-006). | PR-007 | product-manager | Must | pass: program builds and runs in RTL simulation | Demonstration | Frozen |
| REQ-SW-006 | [Pilot] Tape-out effort | The release shall let two students reach sign-off within 6 [A17] weeks. | Student effort (MR-005). | PR-006 | product-manager | Must | <= 6 [A17] weeks in the first course round | Demonstration | Frozen |
| REQ-SW-007 | [Pilot] Documentation | The documentation shall let an outside team reproduce the GDS without help. | Reproducibility (MR-011). | PR-012 | product-manager | Should | pass: outside team reproduces the GDS | Demonstration | Frozen |

## 4. Change control

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD 0.1 | none |

## 5. Withdrawn requirements

None yet.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1.

## Assumptions

- [A1] CoreMark floor of WL-06 [S1].
- [A2] Clock floor of WL-07 [S1].
- [A3] SRAM for course software: two macros of 1024 x 32 bits, chief-architect estimate.
- [A4] Die cap: about 1.5 mm x 1.5 mm, the die-size estimate of nre-cost-model.md plus margin.
- [A5] User-area share of WL-08 [S1].
- [A6] Logic cap from the die-size estimate (about 50 kGE plus 10%).
- [A7] Active power cap for a lab-board supply; estimate at 1.2 V core.
- [A8] OBI widths: 32-bit data and address, the core's native bus.
- [A9] One console UART at 115200 baud; no second software world needs its own console.
- [A10] GPIO count for LEDs, switches and student signals on the lab board.
- [A11] One timer; no watchdog role in a lab chip.
- [A12] Pad cap from the pin roles plus supply pads.
- [A13] Package pin cap for a low-cost QFN.
- [A14] RTL line target of WL-01 [S1].
- [A15] Flow-script target of WL-02 [S1].
- [A16] Flow-runtime target of WL-03 [S1].
- [A17] Student-effort target of WL-04 [S1].
