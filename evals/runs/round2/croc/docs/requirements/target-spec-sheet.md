# Finch open teaching SoC: target specification

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Target
**Owner:** chief-architect
**Sign-off:** PPA budget and spec sheet reviewed by chief-architect on 2026-12-14; ADR-0001 to ADR-0003 proposed.

> Target values traced to `REQ-` IDs. The shuttle chip is the product, so every row is in the pilot table.

## 1. Key features

- Readable: at most 5000 [A16] lines of SoC RTL and 1500 [A17] lines of flow scripts (SPEC-522, SPEC-523).
- Open end to end: open tools and the open IHP SG13G2 PDK [S1] (SPEC-501, SPEC-502, SPEC-525).
- RV32IMC core, 8 [A4] KiB SRAM, UART, 16 [A12] GPIO, timer and JTAG debug on an OBI bus (SPEC-503, SPEC-507, SPEC-513 to SPEC-516, SPEC-520).
- A user area of at least 25% [A6] of the core with its own bus ports (SPEC-509, SPEC-517).

## 2. Block diagram

```mermaid
flowchart LR
  JTAG["JTAG"] --> DM["Debug module"]
  DM --> XBAR["OBI crossbar"]
  CPU["RV32IMC core"] --> XBAR
  XBAR --> SRAM["SRAM 2 banks"]
  XBAR --> PER["UART, GPIO, timer"]
  XBAR <--> USER["User area"]
```

## 3. Production target

None: no production track; the shuttle chip below is the product.

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | PDK and process | — | IHP SG13G2 0.13 µm open PDK | — | — | open-source tape-in (ADR-0001) | REQ-PROC-001 | [S1] | High |
| SPEC-502 | Software | EDA flow | — | open-source tools only (synthesis, place-and-route, layout) | — | — | — | REQ-PROC-002 | [A1] | High |
| SPEC-503 | Compute | CPU core and ISA | — | 32-bit RISC-V RV32IMC, reused open core | — | — | ADR-0002 | REQ-PERF-001 | [S2] | High |
| SPEC-504 | Compute | CoreMark per MHz | 2.0 [A2] | 2.47 [S2] | — | CoreMark/MHz | EEMBC rules; Typ is the reused core's published figure | REQ-PERF-002 | [S2] | Medium |
| SPEC-505 | Clock | System clock | 50 [A3] | — | — | MHz | typical corner, 1.2 V core [S1] | REQ-CLK-001 | [A3] | Low |
| SPEC-506 | Clock | Clock domains | — | system clock and JTAG test clock | — | — | — | REQ-CLK-002 | [A1] | High |
| SPEC-507 | Memory | SRAM | — | 8 [A4] | — | KiB | 2 banks of 1024 x 32-bit macros | REQ-MEM-001 | [S3] | High |
| SPEC-508 | Area | Die area | — | — | 2.25 [A5] | mm² | including pad and seal ring | REQ-AREA-001 | [A5] | Medium |
| SPEC-509 | Area | User area share | 25 [A6] | — | — | % of core area | floorplan | REQ-AREA-002 | WL-08 | Medium |
| SPEC-510 | Area | Logic size outside the user area | — | 50 [A7] | 55 [A7] | kGE | after synthesis | REQ-AREA-003 | [A7] | Low |
| SPEC-511 | Power | Active power | — | — | 20 [A8] | mW | CoreMark at 50 MHz, lab board | REQ-PWR-001 | [A8] | Low |
| SPEC-512 | Power | Sleep power | — | — | 3 [A9] | mW | core in wait-for-interrupt | REQ-PWR-002 | [A9] | Low |
| SPEC-513 | Interfaces | On-chip bus | — | OBI, 32-bit data, 32-bit address, crossbar | — | — | ADR-0003 | REQ-IF-001 | [A10] | High |
| SPEC-514 | Interfaces | UART | — | 1 [A11] | — | instances | 115200 baud console | REQ-IF-002 | [A11] | High |
| SPEC-515 | Interfaces | GPIO | — | 16 [A12] | — | pins | — | REQ-IF-003 | [A12] | Medium |
| SPEC-516 | Interfaces | Timer | — | 1 [A11] | — | instances | interrupt to the core | REQ-IF-004 | [A11] | High |
| SPEC-517 | Interfaces | User-area bus ports | — | 1 manager and 1 subordinate, OBI 32-bit | — | — | — | REQ-IF-005 | [A10] | High |
| SPEC-518 | Package | Pads | — | 36 [A13] | 40 [A13] | pads | including 8 supply pads | REQ-IF-006 | [A13] | Medium |
| SPEC-519 | Package | Package | — | QFN | 48 [A14] | pins | low-cost standard package | REQ-PKG-001 | [A14] | Medium |
| SPEC-520 | Debug | Debug port | — | JTAG to a RISC-V debug module; loads programs | — | — | TCK at most 10 MHz [A15] | REQ-DBG-001 | [A15] | High |
| SPEC-521 | Software | Boot | — | program loaded over JTAG prints over the UART | — | — | WL-05, WL-09 | REQ-PERF-003, REQ-SW-005 | WL-09 | High |
| SPEC-522 | Software | SoC RTL size | — | — | 5000 [A16] | lines | excluding vendored core and debug IP | REQ-SW-002 | WL-01 | Medium |
| SPEC-523 | Software | Flow scripts size | — | — | 1500 [A17] | lines | all flow scripts | REQ-SW-003 | WL-02 | Medium |
| SPEC-524 | Software | Flow runtime | — | — | 1 [A18] | hour | RTL to GDS, container, 4-core laptop | REQ-SW-004 | WL-03 | Low |
| SPEC-525 | Software | Licences | — | open-source licences for all RTL, scripts and software | — | — | — | REQ-SW-001 | [A1] | High |
| SPEC-526 | Software | Student tape-out effort | — | — | 6 [A19] | weeks | two students | REQ-SW-006 | WL-04 | Low |
| SPEC-527 | Reliability | Characterisation conditions | — | laboratory ambient only | — | — | — | REQ-REL-001 | [A1] | High |

## 5. Categories not covered

- Numerics: n/a, no reduced number formats; the datapath width is in SPEC-503.
- Thermal: n/a, laboratory use only (SPEC-527).
- Security: n/a, out of scope in the MRD.

## 6. Comparison with top competitors

| Metric | OURS (target) | COMP-efabless-caravel | COMP-epfl-x-heep | Basis |
| --- | --- | --- | --- | --- |
| Readability | at most 5000 [A16] lines | not stated | configurable platform | competitors.md |
| Open flow | open tools and PDK | open SKY130 flow | commercial synthesis for silicon | competitors.md |
| Silicon | IHP SG13G2 [S1] | SKY130 harness | 65 nm | competitors.md |

## 7. Open items

- OI-01: confirm the 50 MHz [A3] clock with the first synthesis; owner chief-architect; RISK-007.
- OI-02: IO cell data for pad limits; owner requirements-engineer.

## 8. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS 0.1 and PPA budget 0.1 |

## Sources

- [S1] IHP-Open-PDK README (SG13G2, 0.13 µm, 1.2 V core). https://github.com/IHP-GmbH/IHP-Open-PDK
- [S2] lowRISC Ibex README ("small" RV32IMC, 2.47 CoreMark/MHz). https://github.com/lowRISC/ibex
- [S3] Tiny Tapeout memory specification (IHP 1024x32 SRAM macro). https://tinytapeout.com/specs/memory/

## Assumptions

- [A1] Scope of the SRS row named in Req.
- [A2] CoreMark floor of REQ-PERF-002.
- [A3] Clock floor of REQ-CLK-001.
- [A4] SRAM of REQ-MEM-001 and the SRAM tree of ppa-budget.md.
- [A5] Die cap of REQ-AREA-001 and the area root of ppa-budget.md.
- [A6] User-area share of REQ-AREA-002.
- [A7] Logic tree of ppa-budget.md (50 allocated, 55 cap).
- [A8] Active power root of ppa-budget.md.
- [A9] Idle power root of ppa-budget.md.
- [A10] Bus of REQ-IF-001 and REQ-IF-005 (ADR-0003).
- [A11] Instance counts of interfaces.md.
- [A12] GPIO count of REQ-IF-003.
- [A13] Pad budget of interfaces.md and the cap of REQ-IF-006.
- [A14] Package cap of REQ-PKG-001.
- [A15] TCK limit of interfaces.md.
- [A16] RTL line target of REQ-SW-002.
- [A17] Flow-script target of REQ-SW-003.
- [A18] Flow-runtime target of REQ-SW-004.
- [A19] Student-effort target of REQ-SW-006.
