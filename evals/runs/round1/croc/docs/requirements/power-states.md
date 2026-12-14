# Power states: Finch teaching SoC

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** standalone microcontroller (run, sleep, reset, off), per the power-state-spec skill's microcontroller mapping

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Run | Core executing at the system clock; SRAM, bus and peripherals clocked | 14 [A1] | mW | — | — | — | REQ-PWR-001 |
| Sleep (WFI) | Core clock gated in WFI; SRAM, timer, UART and GPIO stay clocked; all state kept | 6 [A2] | mW | <= 4 cycles [A3] | <= 4 cycles [A3] | Timer interrupt, GPIO interrupt, UART interrupt, student-area interrupt, debug request | REQ-PWR-002 |
| Reset | Reset pin held low; registers cleared; SRAM contents not guaranteed | 2 [A4] | mW | 1 cycle [A5] | <= 16 cycles [A5] | Reset pin released | REQ-CLK-002 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | First chip running WL-02 at 50 MHz, core and IO supplies | 22 [A6] | mW | — | — | — | REQ-PWR-001 |
| Clock-stopped (pilot) | Bench stops the external clock; state kept | 2 [A4] | mW | 1 cycle [A5] | 1 cycle [A5] | Bench restarts the clock | REQ-DBG-001 |
| Off (pilot) | Supplies removed; nothing kept; program reloaded over JTAG | 0 [A7] | mW | <= 1 ms [A8] | <= 10 ms [A8] | Power applied, reset released, program loaded over JTAG | REQ-DBG-002 |

## 3. Host mapping

| Device state | Core mechanism | Notes |
| --- | --- | --- |
| Run | Normal execution | — |
| Sleep (WFI) | RISC-V WFI instruction; core clock gate | No deep sleep or power gating: no power switches in the open flow [A9] |
| Reset | Reset pin | — |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Run | Sleep (WFI) | WFI executed | Pipeline drains; core clock gated | Entry latency of Sleep |
| Sleep (WFI) | Run | Enabled interrupt or debug request | Core clock ungated; handler starts | Exit latency of Sleep; REQ-PERF-002 |
| Reset | Run | Reset released and FETCH_EN high | Core fetches from SRAM after JTAG load | Exit latency of Reset |

## 5. DVFS operating points

Single operating point: 1.2 V [S1] core at 50 MHz [A10]; no DVFS.

## 6. Platform hooks

- None beyond the WFI clock gate; the bench supplies power.

## Sources

- [S1] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14): 1.2 V logic supply.

## Assumptions

- [A1] Run power: core logic 9 mW plus SRAM 5 mW at 50 MHz, from ppa-budget.md; IO excluded.
- [A2] Sleep power: core clock tree and core logic off; SRAM idle, peripherals and leakage remain.
- [A3] Clock gate and ungate within 4 cycles.
- [A4] Leakage and clock-tree residue with the clock stopped or in reset, 0.13 µm logic; Low confidence.
- [A5] Synchronous reset and clock restart timing.
- [A6] Pilot active power from the pilot power budget (22 mW allocated of 25 mW).
- [A7] No supply, no power.
- [A8] Bench supply ramps, reset release and JTAG program load.
- [A9] The open flow on this PDK is used without power switches or retention cells.
- [A10] Clock target from REQ-CLK-001.
