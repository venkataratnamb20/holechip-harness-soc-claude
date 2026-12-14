# Finch teaching SoC target specification

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md`
**Sign-off:** PPA budget and spec-sheet numbers reviewed and accepted by chief-architect on 2026-12-14 (ADR-0001, ADR-0002, ADR-0003).

> Target specification: values are design targets traced to `REQ-` IDs. Parameters follow the target-spec-sheet skill's map for microcontrollers (`references/non-npu-socs.md`).

## 1. Key features

- RV32IMC two-stage RISC-V core, at least 2.0 [A2] CoreMark/MHz (SPEC-001, SPEC-002).
- 8 KiB [A4] on-chip SRAM in two banks, OBI bus, UART, 16 [A6] GPIO, 64-bit timer and JTAG debug (SPEC-004 to SPEC-010).
- Student area of at least 25% [A8] of the core with OBI manager, subordinate, interrupt and 4 [A6] IO pads (SPEC-011, SPEC-012).
- Whole SoC on a 2 mm² [A9] IHP SG13G2 die in a 48-pin [A10] package (SPEC-501 to SPEC-504).
- At most 5000 [A12] lines of SoC RTL; full open flow on a laptop in 60 [A12] minutes (SPEC-013, SPEC-014).

## 2. Block diagram

```mermaid
flowchart LR
  JTAG["JTAG debug transport"] --> DM["RISC-V debug module"]
  CORE["RV32IMC 2-stage core"] --> XBAR["OBI interconnect"]
  DM --> XBAR
  XBAR --> SRAM0["SRAM bank 0, 4 KiB"]
  XBAR --> SRAM1["SRAM bank 1, 4 KiB"]
  XBAR --> PERI["UART, GPIO, timer, SoC registers"]
  XBAR <--> USER["Student area: OBI manager and subordinate, IRQ, 4 IO"]
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | CPU core | — | RV32IMC, 2-stage pipeline, reused open core | — | — | ADR-0002 | REQ-PROC-005 | COMP-openhw-cv32e20 | High |
| SPEC-002 | Compute | CoreMark per MHz | 2.0 [A2] | — | — | CoreMark/MHz | from on-chip SRAM, GCC, 8 KiB build | REQ-PERF-001 | WL-02 | Medium |
| SPEC-003 | Compute | Timer interrupt latency | — | — | 20 [A3] | cycles | WL-03 | REQ-PERF-002 | WL-03 | Medium |
| SPEC-004 | Interfaces | On-chip bus | — | OpenHW OBI, 32-bit | — | — | ADR-0003 | REQ-IF-001 | [A5] | High |
| SPEC-005 | Memory | On-chip SRAM | — | 8 [A4] in 2 banks of 1024 x 32 | — | KiB | instruction and data | REQ-MEM-001 | [A4] | Medium |
| SPEC-006 | Memory | External memory | — | none | — | — | — | REQ-MEM-002 | [A4] | High |
| SPEC-007 | Interfaces | UART | — | 1 port, TX and RX, 115200 [A6] baud | — | — | — | REQ-IF-002 | [A6] | High |
| SPEC-008 | Interfaces | GPIO | — | 16 [A6] | — | pins | per-pin direction | REQ-IF-003 | [A6] | High |
| SPEC-009 | Debug | Debug and program load | — | RISC-V external debug over JTAG; programs loaded into SRAM, no boot ROM | — | — | ADR-0003 | REQ-DBG-001, REQ-DBG-002 | [A5] | High |
| SPEC-010 | Clock | Timer | — | 64-bit [A7] machine timer with compare interrupt | — | — | — | REQ-IF-004 | [A7] | High |
| SPEC-011 | Area | Student area share of core | 25 [A8] | — | — | % | floorplan | REQ-AREA-002 | [A8] | Medium |
| SPEC-012 | Interfaces | Student-area ports | — | OBI manager, OBI subordinate, 1 interrupt, 4 [A6] IO pads | — | — | — | REQ-IF-005 | [A6] | High |
| SPEC-013 | Software | SoC RTL size, excluding the core | — | — | 5000 [A12] | lines | line count | REQ-PROC-004 | WL-05 | Medium |
| SPEC-014 | Software | Flow runtime on the reference laptop | — | — | 60 [A12] | min | container flow, RTL to GDS | REQ-PROC-003 | WL-04 | Low |
| SPEC-015 | Software | Software kit | — | RISC-V GCC, linker script, UART, GPIO and timer drivers, debugger configuration | — | — | — | REQ-SW-001, REQ-SW-002 | [A5] | High |
| SPEC-016 | Software | Licences | — | OSI-approved open source for all files | — | — | — | REQ-SW-003 | [A5] | High |
| SPEC-017 | Process | EDA flow | — | open tools only, RTL to GDS | — | — | — | REQ-PROC-002 | [A5] | High |
| SPEC-018 | Security | Security features | — | none; debug unlocked by design | — | — | non-goal | REQ-SEC-001 | [A5] | High |
| SPEC-019 | Power | Sleep mode | — | core clock gated on WFI | — | — | power-states.md | REQ-PWR-002 | [A5] | Medium |
| SPEC-020 | Software | Course material | 3 [A12] | — | — | exercises | completed by a test student alone | REQ-SW-004 | [A12] | Low |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Process and PDK | — | IHP SG13G2 0.13 µm BiCMOS, open PDK [S1] | — | — | ADR-0001 | REQ-PROC-001 | [S1] | High |
| SPEC-502 | Area | Die area | — | 1.96 [A9] (1.4 by 1.4 mm) | 2.0 [A9] | mm² | including pad ring | REQ-AREA-001 | [A9] | Medium |
| SPEC-503 | Package | Package | — | low-cost 48-pin [A10] standard package | — | — | — | REQ-PKG-001 | [A10] | Low |
| SPEC-504 | Interfaces | Pad budget | — | 32 [A10] signal, 16 [A10] power | 48 [A10] | pads | interfaces.md | REQ-IF-006 | [A10] | Medium |
| SPEC-505 | Clock | System clock | 50 [A1] | — | — | MHz | typical corner, 1.2 V [S1] | REQ-CLK-001 | [A1] | Medium |
| SPEC-506 | Clock | Clock and reset inputs | — | 1 external clock, 1 active-low reset, no PLL | — | — | — | REQ-CLK-002 | [A1] | High |
| SPEC-507 | Power | Total chip power, WL-02 | — | — | 25 [A11] | mW | 50 MHz, 1.2 V core and 3.3 V IO [S1] | REQ-PWR-001 | [A11] | Low |
| SPEC-508 | Compute | Boot to first UART character | — | — | 10 [A3] | ms | program loaded over JTAG | REQ-PERF-003 | WL-01 | Medium |
| SPEC-509 | Reliability | Characterisation conditions | — | laboratory ambient only | — | — | — | REQ-REL-001 | [A13] | High |
| SPEC-510 | Thermal | Ambient during characterisation | — | 25 [A13] | — | °C | laboratory | REQ-REL-001 | [A13] | High |

## 5. Comparison with top competitors

From `docs/competition/scorecard.md` (top adjusted totals) and `docs/competition/competitors.md`.

| Metric | OURS (target) | COMP-efabless-caravel | COMP-epfl-x-heep | Basis |
| --- | --- | --- | --- | --- |
| Silicon of the student's own | whole SoC on a 2 mm² IHP die [A9] | user area 2.92 by 3.52 mm in a harness [S2] | 6 mm² chip on TSMC 65 nm [S3] | Different nodes and models |
| CPU | RV32IMC 2-stage, at least 2.0 CoreMark/MHz [A2] | PicoRV32 management SoC [S2] | CV32E20 to CV32E40P [S3] | Not normalized beyond CoreMark/MHz |
| On-chip bus | OBI | Wishbone [S2] | OBI [S3] | Documents |
| SRAM | 8 KiB [A4] | n/a | 8 banks of 32 KiB [S3] | Documents |

## 6. Open items

- OI-01: confirm IHP SRAM macro sizes and IO-cell dimensions against SPEC-005 and SPEC-502; owner chief-architect; due G3; RISK-009.
- OI-02: confirm packaging options with the run organiser for SPEC-503; owner program-manager; due G8; RISK-007.

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS 1.0 and PPA budget 0.1 |

## Sources

- [S1] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14).
- [S2] `docs/competition/competitors.md` r1, COMP-efabless-caravel row (Caravel README).
- [S3] `docs/competition/competitors.md` r1, COMP-epfl-x-heep row (X-HEEP preprint).

## Assumptions

- [A1] Clock target from REQ-CLK-001.
- [A2] CoreMark floor from REQ-PERF-001.
- [A3] Latency and boot targets from REQ-PERF-002 and REQ-PERF-003.
- [A4] SRAM size and organisation from REQ-MEM-001.
- [A5] Qualitative values from the SRS rows and ADR-0002 and ADR-0003.
- [A6] UART, GPIO and student-area figures from REQ-IF-002, REQ-IF-003, REQ-IF-005.
- [A7] Timer width from REQ-IF-004.
- [A8] Student-area floor from REQ-AREA-002.
- [A9] Die area from REQ-AREA-001 and srs.md section 4.
- [A10] Pad and package figures from REQ-IF-006 and REQ-PKG-001.
- [A11] Power cap from REQ-PWR-001.
- [A12] RTL size, flow runtime and course-material targets from REQ-PROC-004, REQ-PROC-003, REQ-SW-004.
- [A13] 25 °C laboratory ambient from REQ-REL-001.
