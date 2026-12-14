# Power states: Heron accelerator generator

**Product:** Heron open DNN accelerator generator and its default configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** IP block inside a RISC-V SoC tile (production); block on the lab's shared test chip (pilot)

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Commands executing; array, scratchpad, accumulator and DMA clocked at the target clock | 500 [A1] | mW | — | — | — | REQ-PWR-001 |
| Idle, clock-gated | Command queue empty; array and memory clocks gated; scratchpad and accumulator contents and configuration kept | 30 [A2] | mW | <= 16 cycles [A3] | <= 4 cycles [A3] | New coprocessor command | REQ-PWR-002 |
| Reset | Host tile reset asserted; configuration cleared; memory contents not guaranteed | 30 [A2] | mW | 1 cycle [A4] | <= 64 cycles [A4] | Reset released by the SoC | REQ-PWR-002, REQ-CLK-003 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | Test chip running WL-10 at the bring-up clock or faster | 500 [A1] | mW | — | — | — | REQ-PWR-001, REQ-CLK-002 |
| Clock-stopped (pilot) | Reference clock stopped by the bench; state kept | 30 [A2] | mW | 1 cycle [A4] | 1 cycle [A4] | Bench restarts the clock | REQ-PWR-002 |
| Off (pilot) | Test chip unpowered; nothing kept | 0 [A5] | mW | <= 1 ms [A6] | <= 10 ms [A6] | Power applied, then reset and program load over JTAG | REQ-DBG-002 |

## 3. Host mapping

| Device state | Host or SoC state | Notes |
| --- | --- | --- |
| Active | Host core running; accelerator busy | The host may run other layers in parallel |
| Idle, clock-gated | Host core running or in WFI | Gating is local; no OS involvement |
| Reset | SoC reset | No separate power domain in the default configuration [A7] |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Active | Idle, clock-gated | Command queue empty and DMA drained | Finish the in-flight tile; drain DMA; gate clocks | Entry latency of Idle |
| Idle, clock-gated | Active | Coprocessor command arrives | Ungate clocks; accept the command | Exit latency of Idle |
| Reset | Active | SoC reset released | Clear configuration; wait for the first command | Exit latency of Reset |

## 5. DVFS operating points

Single operating point: nominal core voltage of the test-chip node at the 1 GHz [A8] target clock; no DVFS in the default configuration [A7].

## 6. Platform hooks

- No device-level power management interface: the SoC controls power, and the accelerator only gates its own clocks [A7].

## Sources

- None external.

## Assumptions

- [A1] Active power equals the REQ-PWR-001 cap at the target clock on WL-07.
- [A2] Idle power: leakage of about 0.8 mm2 of logic and SRAM in a 16 nm-class node plus ungated clock-tree residue; chief-architect estimate, Low confidence.
- [A3] Clock-gate entry after pipeline drain of up to 16 cycles; ungating in 4 cycles.
- [A4] Synchronous reset in 1 cycle; up to 64 cycles to clear configuration registers.
- [A5] No supply, no power.
- [A6] Bench supply ramps and reset release.
- [A7] The default configuration has no power domain of its own; power gating is left to the SoC integrator.
- [A8] Target clock from REQ-CLK-001.
