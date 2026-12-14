# Power states: Finch open teaching SoC

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** microcontroller on a lab board (shuttle chip)

Microcontroller mapping: run, sleep (core wait-for-interrupt with clock gating) and off; no retention domain and no always-on SRAM, because a lab chip reloads its program over JTAG.

## 1. Pilot states (shuttle chip)

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Run | Core, SRAM, bus and peripherals clocked at 50 MHz [A1] | 20 [A2] | mW | — | — | — | REQ-PWR-001, REQ-PWR-002 |
| Sleep | Core in wait-for-interrupt with its clock gated; SRAM and registers kept | 3 [A3] | mW | <= 10 cycles [A4] | <= 10 cycles [A4] | Timer, GPIO or UART interrupt; debug request | REQ-PWR-002, REQ-IF-004 |
| Reset | Reset held by the lab board; SRAM contents not guaranteed | 3 [A3] | mW | 1 cycle [A4] | <= 100 cycles [A4] | Reset release | REQ-PWR-002 |
| Off | Supplies removed; nothing kept | 0 [A5] | mW | — | <= 1 ms [A6] | Power applied, then reset and program reload over JTAG | REQ-PWR-002, REQ-DBG-001 |

## 2. Host mapping

| State | Lab view |
| --- | --- |
| Run | Program running; serial output active |
| Sleep | Program waiting on an interrupt |
| Reset, Off | Board controls reset and supplies |

## 3. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Run | Sleep | Software executes wait-for-interrupt | Core clock gated | Sleep entry |
| Sleep | Run | Interrupt or debug request | Clock ungated | Sleep exit |
| Off | Run | Power and reset release | Debug module loads the program | Off exit plus load time |

## 4. DVFS operating points

One point: 50 MHz [A1] at the nominal 1.2 V core supply [S1].

## 5. Platform hooks

- None beyond reset and supplies on the lab board.

## Sources

- [S1] IHP-Open-PDK README: 1.2 V thin-oxide logic. https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] Clock of REQ-CLK-001.
- [A2] Power root "Chip, active at 50 MHz" of ppa-budget.md (estimate, Low confidence).
- [A3] Idle-power root "Chip, core in wait-for-interrupt" of ppa-budget.md; reset assumed no lower.
- [A4] Cycle counts of the core's sleep and reset logic, estimate.
- [A5] No supply, no power.
- [A6] Supply ramp on the lab board, estimate.
