# Power states: Kestrel open silicon root of trust

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** discrete chip on a platform standby rail (production); FPGA prototype (pilot)

The microcontroller adaptation of power-state-spec applies: run, sleep, deep sleep and off, mapped to the RISC-V core's wait-for-interrupt.

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Core at 100 MHz [A1]; crypto engines and SPI running | 150 [A2] | mW | — | — | — | REQ-PWR-001, REQ-PWR-002 |
| Sleep | Core in wait-for-interrupt; clocks gated except always-on and interfaces | 10 [A3] | mW | <= 10 µs [A4] | <= 10 µs [A4] | SPI command, GPIO, I2C, timer | REQ-PWR-002 |
| Deep sleep | Main domain off; retention SRAM and always-on timer kept | 0.1 [A5] | mW | <= 1 ms [A6] | <= 5 ms [A6] | GPIO, always-on timer, host SPI chip select | REQ-PWR-002 |
| Off | No supply | 0 [A7] | mW | — | <= 50 ms [A8] | Power-on reset, followed by verified boot | REQ-PWR-002, REQ-SEC-001 |

## 2. Pilot states (FPGA)

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | 50 MHz [A9] FPGA clock running WL-09 | 3000 [A10] | mW | — | — | — | REQ-CLK-002 |

## 3. Host mapping

| Device state | Platform view | Notes |
| --- | --- | --- |
| Active | Platform booting or RoT serving commands | Host reset gated during WL-02 |
| Sleep | Platform running, RoT idle | Wakes on host SPI traffic |
| Deep sleep | Platform in standby (client and IoT) | Host flash not protected while asleep; firmware re-verifies on wake |
| Off | Standby rail off | Full verified boot on power-up |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Active | Sleep | Firmware idle | wait-for-interrupt; gate clocks | Sleep entry latency |
| Sleep | Deep sleep | Firmware request | Save state to retention SRAM; power main domain off | Deep-sleep entry latency |
| Deep sleep | Active | Wake source | Power main domain; ROM re-verifies firmware (REQ-SEC-001); restore state | Deep-sleep exit latency |
| Off | Active | Power-on reset | ROM verified boot (REQ-PERF-001) | Off exit latency |

## 5. DVFS operating points

One operating point: 100 MHz [A1] at the partner library's nominal voltage. The pilot runs at 50 MHz [A9].

## 6. Platform hooks

- Host reset and power-good GPIO (interfaces.md); no thermal throttle needed at the active power cap.

## Sources

None; all numbers are chief-architect estimates.

## Assumptions

- [A1] Core clock of REQ-CLK-001.
- [A2] Active power cap of REQ-PWR-001.
- [A3] Sleep power: leakage of a 40 nm-class die with embedded flash plus always-on logic; estimate.
- [A4] Clock ungate and interrupt latency.
- [A5] Deep-sleep power: retention SRAM and always-on domain only; estimate.
- [A6] Power-switch ramp and state save or restore; ROM re-verification counted in the exit.
- [A7] No supply, no power.
- [A8] Off exit equals the REQ-PERF-001 boot time plus supply ramp.
- [A9] Pilot clock of REQ-CLK-002.
- [A10] FPGA power, order-of-magnitude estimate; not budgeted.
