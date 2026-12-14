# Power states: Lynx open inference accelerator

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** IP block in an SoC (production); FPGA reference platform (pilot)

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Core clock running at 500 MHz [A1]; MAC array, buffer and DMA working on a task | 100 [A2] | mW | — | — | — | REQ-PWR-001, REQ-PWR-003 |
| Idle | Core clock gated by the IP when no task is queued; registers and buffer contents kept | 5 [A3] | mW | <= 16 core cycles [A4] | <= 16 core cycles [A4] | Host register write that starts a task | REQ-PWR-003 |
| Off | Power domain switched off by the SoC; nothing kept; driver reprograms all registers on power-up | 0 [A5] | mW | <= 10 µs [A6] | <= 100 µs [A6] | SoC power controller restores the domain, then reset | REQ-PWR-003 |

## 2. Pilot states (FPGA)

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | 100 MHz [A7] FPGA clock running WL-09 | 2000 [A8] | mW | — | — | — | REQ-CLK-003 |
| Idle (pilot) | Same clock gating as production, on FPGA | 1000 [A8] | mW | <= 16 core cycles [A4] | <= 16 core cycles [A4] | Host register write | REQ-PWR-003 |

## 3. Host mapping

| Device state | Host view | Notes |
| --- | --- | --- |
| Active | Task submitted by the driver | Interrupt on completion (REQ-IF-003) |
| Idle | Device present, no task | Entered automatically; no driver action |
| Off | SoC power domain off | Driver saves nothing; reprograms on resume |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Active | Idle | Task queue empty | Finish last write; gate core clock | Idle entry latency |
| Idle | Active | Driver starts a task | Ungate core clock; start DMA | Idle exit latency |
| Idle | Off | SoC power manager | Driver confirms idle; SoC isolates and switches the domain | Off entry latency |
| Off | Idle | SoC power manager | Domain on; reset; driver reprograms registers | Off exit latency |

## 5. DVFS operating points

One operating point: 500 MHz [A1] at the reference library's nominal voltage. Voltage and frequency scaling belongs to the integrating SoC; the IP has no internal regulators. The pilot runs at 100 MHz [A7].

## 6. Platform hooks

- No temperature sensor or throttle input in the IP; the SoC throttles by clock.
- The idle state needs no host latency-tolerance reporting because the IP sits behind on-chip buses.

## Sources

None; all numbers are chief-architect estimates listed below.

## Assumptions

- [A1] Reference core clock of REQ-CLK-001.
- [A2] Active power cap of REQ-PWR-001.
- [A3] Idle power: leakage of the 128 KB buffer and logic in the 28 nm-class reference process plus ungated register-clock logic; estimate.
- [A4] Clock-gate enable through a short pipeline; interface latency target of REQ-IF-003.
- [A5] No supply, no power.
- [A6] Power-switch ramp and isolation release in the SoC; the driver's register reload is outside this bound.
- [A7] Pilot clock of REQ-CLK-003.
- [A8] FPGA dynamic plus static power of the accelerator region, order-of-magnitude estimate; not a product metric and not budgeted.
