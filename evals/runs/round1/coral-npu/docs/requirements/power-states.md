# Power states: Wren open NPU

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Integration:** IP block inside a partner SoC (production); pilot test die on a bring-up board (pilot)

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Run | Core, vector and matrix units clocked; local memories active | 100 [A1] | mW | — | — | — | REQ-PWR-003, REQ-PWR-005 |
| Idle | Clocks gated; all state and local memories kept | 1 [A2] | mW | <= 10 cycles [A3] | <= 10 cycles [A3] | Host register write, interrupt, timer | REQ-PWR-005 |
| Retention | Compute power-gated; local memories in retention; registers saved to retention flops | 0.05 [A4] | mW | <= 10 us [A5] | <= 20 us [A5] | SoC power-controller request, wake interrupt | REQ-PWR-005 |
| Off | NPU power domain removed; nothing kept | 0 [A6] | mW | <= 10 us [A5] | <= 1 ms [A7] | SoC power controller, then reset | REQ-PWR-005 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | Clock running; design enabled | 50 [A8] | mW | — | — | — | REQ-PWR-008 |
| Clock-stopped (pilot) | Board stops the clock; registers and SRAM hold their values | 2 [A9] | mW | 1 clock cycle [A10] | 1 clock cycle [A10] | Board restarts the clock | REQ-PWR-009 |
| Reset (pilot) | RST_N held low; registers cleared; SRAM contents not guaranteed | 2 [A9] | mW | 1 clock cycle [A10] | 1 clock cycle [A10] | Board releases RST_N | REQ-PWR-009 |
| Off (pilot) | Die unpowered; nothing kept | 0 [A6] | mW | <= 1 ms [A11] | <= 10 ms [A11] | Power applied, then reset | REQ-PWR-009 |

## 3. Host mapping

| Device state | SoC power-controller view | Clock | Power domain | Notes |
| --- | --- | --- | --- | --- |
| Run | Active | on | on | Host starts a run through the AXI4 subordinate |
| Idle | Clock-gated | gated | on | Entered when a run completes; the always-on loop returns here between inferences |
| Retention | Retained | off | compute off, memories retained | Model stays resident, so always-on inference resumes without reload |
| Off | Off | off | off | Program and model reload over AXI4 on exit |

## 4. Transitions

| From | To | Trigger | Sequence | Limit |
| --- | --- | --- | --- | --- |
| Run | Idle | Run completes | Raise interrupt; gate clocks | Entry latency of Idle |
| Idle | Retention | Power-controller request | Drain AXI4; save registers; switch compute domain off | Entry latency of Retention |
| Retention | Run | Wake interrupt | Restore power; restore registers; ungate clocks | Exit latency of Retention |
| Off | Run | Power-controller request | Power up; reset; host reloads program and model over AXI4 | Exit latency of Off, excluding the reload time set by the SoC |

## 5. DVFS operating points

| Point | Core voltage | NPU clock | Power | Used for |
| --- | --- | --- | --- | --- |
| Nominal | partner node nominal [A12] | 500 MHz [A12] | 100 mW [A1] | Vision bursts, small-model prefill |
| Low | partner node low voltage [A12] | 100 MHz [A12] | 15 mW [A12] | Always-on audio and sensing |
| Pilot | IHP SG13G2 1.2 V core [A13] | 50 MHz [A8] | 50 mW [A8] | All pilot work; no DVFS |

## 6. Platform hooks

- Idle is the default between always-on inferences; retention keeps the model resident so the always-on loop never reloads weights.
- The NPU exposes no temperature sensor; the SoC owns thermal management.

## Sources

None in this revision; all values are assumptions below.

## Assumptions

- [A1] Run power equals the PPA budget root and REQ-PWR-003.
- [A2] Idle power: clock-gated leakage of the base configuration at a 22 nm-class node, chief-architect estimate.
- [A3] Clock-gate entry and exit in a few cycles.
- [A4] Retention power: leakage of 512 KB of retention SRAM plus retention flops, chief-architect estimate.
- [A5] Power-switch and register save and restore times.
- [A6] Off draws no power from the NPU domain.
- [A7] Power-up and reset release time, excluding program reload.
- [A8] Pilot power and clock from SRS assumptions A15 and A14.
- [A9] Pilot static power with the clock stopped, estimate.
- [A10] One clock cycle to stop or start.
- [A11] Pilot power-up and reset on the bring-up board.
- [A12] Operating points at the partner reference node, chief-architect estimate; the low point serves always-on audio.
- [A13] SG13G2 thin-oxide logic runs at 1.2 V, as stated in the srs area-patterns reference of the plugin.
