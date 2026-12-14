# Power states: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-POWER-STATES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Integration:** an M.2 2280 PCIe endpoint powered from the slot's 3.3 V supply; the host OS manages it through PCI power management (D-states) and link states (L0, L1, L1.2). **Budget file:** `ppa-budget.md` version 1.0; every power and latency number below is that file's root for the state, re-tagged here.

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D0-active (peak) | All blocks on; prefill at the full W4A8 rate with concurrent DRAM traffic; upper bound of the module | 5000 [S1] | mW | — | — | — | REQ-PWR-001, REQ-PWR-007 |
| D0-active (decode) | NPU cluster, 4 MiB SRAM, LPDDR4X and PCIe in L0 while running WL-01 at 8 tokens/s | 3000 [S1] | mW | — | — | — | REQ-PWR-002, REQ-PWR-005 |
| D0-idle | NPU clocks gated; SRAM powered; 4 GB DRAM in self-refresh with the model kept; PCIe link in L1 | 400 [S1] | mW | <= 1 ms [S1] | <= 1 ms [S1] | Host doorbell write, PCIe L1 exit, timer | REQ-PWR-003 |
| D3hot-standby | NPU and SRAM power-gated; NPU context saved to DRAM; DRAM in self-refresh keeps the model; always-on logic and PCIe in L1.2 | 150 [S1] | mW | <= 10 ms [S1] | <= 20 ms [S1] | Host D0 request, PCIe wake (PME) | REQ-PWR-004 |
| D3cold-off | 3.3 V removed by the host; nothing retained | 0 [A1] | mW | <= 10 ms [S1] | <= 2 s [S1] | Host power-on | REQ-PWR-001, REQ-SEC-001 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Run (pilot) | MAC slice, nonlinear units, storage and control clocked at 20 MHz while running WL-18 | 10 [S1] | mW | — | — | — | REQ-PWR-008, REQ-CLK-002 |
| Reset (pilot) | The shuttle holds the tile in reset; storage contents lost | 0 [A2] | mW | <= 1 µs [A2] | <= 1 µs [A2] | Reset release by the dev kit | REQ-IF-005 |

The pilot has no power gating; the shuttle's power switch selects the project, so pilot states are run or reset.

## 3. Host mapping

| Device state | PCI power state | Link state | Driver action |
| --- | --- | --- | --- |
| D0-active (peak), D0-active (decode) | D0 | L0 | Jobs submitted through doorbells |
| D0-idle | D0 | L1 (ASPM) | Driver idles the queue; the device gates clocks after the queue drains |
| D3hot-standby | D3hot | L1.2 | Driver saves nothing; firmware saves the NPU context to DRAM |
| D3cold-off | D3cold | Off | Driver reloads firmware and the model on resume |

## 4. Transitions

| From | To | Trigger | Latency | Steps (budget tree) |
| --- | --- | --- | --- | --- |
| D0-active | D0-idle | Queue empty for 2 ms [A3] | <= 1 ms [S1] | Drain queue, gate NPU clocks, link to L1 (Idle entry latency) |
| D0-idle | D0-active | Doorbell write | <= 1 ms [S1] | Link to L0, ungate clocks, restart queue (Idle exit latency) |
| D0-idle | D3hot-standby | Host runtime suspend | <= 10 ms [S1] | Save context, DRAM self-refresh, power-gate NPU and SRAM, link to L1.2 (Standby entry latency) |
| D3hot-standby | D0-active | Host resume | <= 20 ms [S1] | Link to L0, power ramp, restore context, 10 ms D3hot-to-D0 recovery (Standby exit latency) |
| Any | D3cold-off | Host removes 3.3 V | <= 10 ms [S1] | Stop (Off entry latency) |
| D3cold-off | D0-active | Host applies 3.3 V | <= 2 s [S1] | Reset, boot ROM, link training, signed firmware, model reload (Off exit latency) |

## 5. Duty-cycle average power

An edge-box assistant duty cycle: chat 10% of the time, idle between turns 60%, standby overnight 30% [A3].

| State | Residency | Power | Contribution |
| --- | --- | --- | --- |
| D0-active (decode) | 10% [A3] | 3000 mW [S1] | 300 mW [S1][A3] |
| D0-idle | 60% [A3] | 400 mW [S1] | 240 mW [S1][A3] |
| D3hot-standby | 30% [A3] | 150 mW [S1] | 45 mW [S1][A3] |
| **Average** | 100% | | 585 mW [S1][A3] |

## 6. DVFS operating points

| Point | NPU clock | Use | Basis |
| --- | --- | --- | --- |
| Nominal | 1.0 GHz [S2] | Prefill and vision at full rate | REQ-CLK-001 |
| Decode | 0.5 GHz [A4] | Memory-bound decode; halves NPU dynamic power with no loss of tokens/s | REQ-PWR-002 |
| Throttle | Stepped down from 1.0 GHz until the junction is at or below 105 °C [S2] | Thermal protection in a fanless slot | REQ-REL-002 |

## 7. Platform hooks

- PCI power management capability (D0, D3hot, D3cold) and ASPM L1 with L1.2 substates on the link (REQ-IF-001).
- A runtime-suspend hook in the Linux driver that moves the module to D3hot-standby after an idle timeout (REQ-SW-001).
- A junction-temperature sensor read by firmware for throttling and exposed to the host (REQ-REL-002).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, version 1.0 (approved for G2): roots of Power (production) 5000 mW, Decode power (production) 3000 mW, Idle power (production) 400 mW, Retention power (production) 150 mW, Power (pilot) 10 mW; Idle entry and exit 1000 µs; Standby entry 10000 µs and exit 20000 µs; Off entry 10000 µs and exit 2000000 µs.
- [S2] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved for G2): REQ-CLK-001 (1.0 GHz) and REQ-REL-002 (junction at or below 105 °C).

## Assumptions

- [A1] D3cold-off draws no module power because the host removes the 3.3 V supply.
- [A2] Pilot reset: the shuttle's reset and project-select logic gate the tile; contents are lost; latency is a few clock cycles at 20 MHz.
- [A3] Idle timeout of 2 ms and the duty cycle of an edge-box assistant, set by the product manager; S4 refines them from field traces.
- [A4] Decode is memory-bound, so the NPU clock can halve during decode without losing tokens/s; S4 confirms with the performance model.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: five production states, two pilot states, host mapping, transitions, duty cycle and DVFS points from the PPA budget |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
