# Power states: Otter open accelerator

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** accelerator in the FPGA fabric of a Zynq SoC board (production and pilot)

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active | Bitstream loaded; instruction stream running | 1500 [A1] | mW | — | — | — | REQ-PWR-001, REQ-PWR-002 |
| Idle | Bitstream loaded; no instruction stream; clocks running | 500 [A2] | mW | <= 1 us [A3] | <= 1 us [A3] | Driver writes the start register | REQ-PWR-002 |
| Unconfigured | Fabric powered, no bitstream | 100 [A4] | mW | <= 1 s [A5] | <= 1 s [A5] | Driver loads the bitstream | REQ-PWR-002 |
| Off | Board unpowered | 0 [A6] | mW | <= 1 s [A5] | <= 60 s [A7] | Power applied, operating system boots | REQ-PWR-002 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Board running (pilot) | Whole PYNQ-Z1 board running WL-01 | 5000 [A8] | mW | — | — | — | REQ-PWR-001 |

## 3. Host mapping

| Device state | Host view | Notes |
| --- | --- | --- |
| Active | Driver has submitted an instruction stream | The ARM host polls the completion flag |
| Idle | Accelerator loaded, waiting | Default between runs |
| Unconfigured | Fabric empty | The runtime loads the bitstream on first use |
| Off | Board off | — |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Idle | Active | Driver start | Driver writes the instruction address and start bit | Exit latency of Idle |
| Active | Idle | Final instruction | Units drain; completion flag set | REQ-IF-003 |
| Unconfigured | Idle | First use | Runtime loads the bitstream | Exit latency of Unconfigured |

## 5. DVFS operating points

| Point | Core voltage | NPU clock | Power | Used for |
| --- | --- | --- | --- | --- |
| Single point | device nominal [A9] | 100 MHz [A10] | 1500 mW [A1] | All workloads; no DVFS on the FPGA build |

## 6. Platform hooks

- No temperature sensor or throttle input is used; the board runs at laboratory ambient (REQ-REL-001).

## Sources

None in this revision; all values are assumptions below.

## Assumptions

- [A1] Programmable-logic power of the accelerator while running, chief-architect estimate; equals the PL budget leaf in ppa-budget.md.
- [A2] Fabric power with the design loaded and idle, estimate.
- [A3] One or a few fabric clock cycles to start or stop.
- [A4] Static power of an empty fabric, estimate.
- [A5] Bitstream load and unload time, estimate.
- [A6] No power when the board is off.
- [A7] Board boot time to a running RPC server, estimate.
- [A8] Board power cap from SRS assumption A6.
- [A9] Device nominal supply; no voltage scaling.
- [A10] Fabric clock from SRS assumption A2.
