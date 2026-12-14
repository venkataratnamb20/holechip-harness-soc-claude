# Power states: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-POWER-STATES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Integration:** SIM-1 is a stand-alone MCU, not a host-attached device: its own firmware (Zephyr power management) moves it between states. **Budget file:** `ppa-budget.md` (version 0.1); every Power and latency value below is a root of a budget tree there, re-listed here as [S1]. All values at 3.0 V and 25 °C, typical corner [S1].

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Run | Application core at 64 MHz running from NVM; NPU, radio and secure core idle; all 128 KB SRAM powered [S1] | 5.76 [S1] | mW | — | — | — | REQ-PWR-009 |
| Radio RX | Run plus the Bluetooth LE 1M receiver; 3.5 mA at 3.0 V [S1][A1] | 10.5 [S1][A1] | mW | — | — | — | REQ-PWR-005 |
| Radio TX | Run plus the transmitter at 0 dBm; 4.7 mA at 3.0 V [S1][A1] | 14.1 [S1][A1] | mW | — | — | — | REQ-PWR-006 |
| Listening | Application core off; NPU running WL-01 10 times per second from the PDM front end; 16 KB retained; RTC on [S1] | 900 [S1] | µW | <= 20 µs [S1] | <= 50 µs [S1] | NPU keyword interrupt, RTC, GPIO, radio timer | REQ-PWR-003 |
| Sleep | All cores, NPU and radio off; RTC and 32.768 kHz clock on; 16 KB [S1] of SRAM retained | 3.0 [S1] | µW | <= 20 µs [S1] | <= 40 µs [S1] | RTC, GPIO, analog comparator, radio timer | REQ-PWR-004, REQ-MEM-004 |
| Off | Everything off except the PMU and the wake-pin comparator; no SRAM retained; exit is a full secure boot | 0.6 [S1] | µW | <= 10 µs [S1] | <= 60 ms [S1] | Wake pin, reset pin, power-on | REQ-PWR-010, REQ-PERF-004 |

## 2. Pilot tile states

The Tiny Tapeout design has no power gating; it is either clocked or held in reset by the demo board.

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | NPU slice, AES core and host interface clocked at 25 MHz from the 1.8 V core supply [S1] | 5 [S1] | mW | — | — | — | REQ-PWR-011 |

## 3. Host mapping

| SIM-1 state | Zephyr power state | Notes |
| --- | --- | --- |
| Run, Radio RX, Radio TX | active (`PM_STATE_ACTIVE`) | Radio states are entered by the link layer, not by the power manager |
| Listening | runtime idle (`PM_STATE_RUNTIME_IDLE`) with the NPU as a wake source | The NPU and PDM keep running while the core sleeps |
| Sleep | suspend to idle (`PM_STATE_SUSPEND_TO_IDLE`) with 16 KB retention [S1] | Context is in the retained bank |
| Off | soft off (`PM_STATE_SOFT_OFF`) | Wake by pin; boots through secure boot |

The state names are those of the Zephyr power-management API [A2]; the mapping is the SDK's (REQ-SW-001).

## 4. Transitions

| From | To | Trigger | Latency | Source |
| --- | --- | --- | --- | --- |
| Run | Sleep | Idle with no pending work | <= 20 µs [S1] | Sleep entry latency tree |
| Sleep | Run | RTC, GPIO, comparator or radio timer | <= 40 µs [S1] | Sleep exit latency tree |
| Run | Listening | Firmware arms the NPU and PDM, then idles | <= 20 µs [S1] | Sleep entry latency tree (same path) |
| Listening | Run | Keyword detected | <= 50 µs [S1] | Listening exit latency tree |
| Run | Off | Firmware requests off | <= 10 µs [S1] | Off entry latency tree |
| Off | Run | Wake pin | <= 60 ms [S1] | Off exit latency tree (secure boot included) |
| Run | Radio RX or TX | Link-layer event | Set by the radio IP; the 32 MHz crystal start-up is outside these trees [A3] | — |

## 5. Duty-cycle average power

| Duty cycle | Mix | Average current | Average power | Req |
| --- | --- | --- | --- | --- |
| WL-11 beacon | Three 31-byte packets per second at 0 dBm, about 0.4 ms each at 4.7 mA, plus about 2 µC of wake-up and ramp, plus sleep at 1.0 µA [S1][A4] | about 8.6 µA [S1][A4] | about 25.8 µW [S1][A4] | REQ-PWR-007 |
| WL-12 industrial | One anomaly-detection inference per second at 45 µJ, Thread polling and one report per minute, sleep between [S1][A4] | about 21 µA to 26 µA [S1][A4] | about 63 µW to 78 µW [S1][A4] | REQ-PWR-008 |
| WL-07 listening | Listening state continuously | about 251 µA [S1] | about 753 µW [S1] | REQ-PWR-003 |

All three sit inside their targets: 15 µA, 30 µA and 300 µA [S1] (REQ-PWR-007, REQ-PWR-008, REQ-PWR-003).

## 6. DVFS operating points

| Point | Clock | Use | Req |
| --- | --- | --- | --- |
| Nominal | Application core and NPU up to 64 MHz [S1]; secure core up to 32 MHz [A5] | Every active state | REQ-PERF-009, REQ-PERF-010 |

The MVP has one voltage operating point; frequency scaling below 64 MHz is by clock division only [A5].

## 7. Platform hooks

- Zephyr power-management policy selects Sleep or Listening from the next timer event and the NPU arming state (REQ-SW-001).
- The secure core keeps its own clock gate and is woken only by the application core's mailbox or by a security event (glitch detector, debug unlock request) (REQ-SEC-003, REQ-SEC-009).
- Off is entered only after the secure core has stored the anti-rollback counter (REQ-SEC-002).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: roots of the Power (production), RX current, TX current, Listening power, Retention power, Idle power, Power (pilot) and transition-latency trees (sleep entry 20 µs, sleep exit 40 µs, listening exit 50 µs, off entry 10 µs, off exit 60 ms), SRAM capacity (16 KB retained), and their assumptions.

## Assumptions

- [A1] Power = current × 3.0 V: 3.5 mA × 3.0 V = 10.5 mW; 4.7 mA × 3.0 V = 14.1 mW.
- [A2] Zephyr power-state names (`PM_STATE_ACTIVE`, `PM_STATE_RUNTIME_IDLE`, `PM_STATE_SUSPEND_TO_IDLE`, `PM_STATE_SOFT_OFF`) as used by the Zephyr power-management subsystem; not re-read in this round.
- [A3] The 32 MHz crystal start-up time depends on the crystal and the radio IP; S4 adds a radio wake-up tree once the IP is chosen.
- [A4] Duty-cycle arithmetic as in the SRS sizing and the workload catalogue (WL-11, WL-12, version 1.1): beacon about 5.6 µC of TX plus about 2 µC of overhead per second plus 1.0 µA; industrial 15 µA for the inferences, 5 µA to 10 µA for Thread, 1 µA of sleep.
- [A5] Secure-core clock of 32 MHz and the single operating point are chief-architect choices for the MVP (SRS assumption A3).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: six production states and one pilot state from the budget roots, transitions, duty cycles, operating point and platform hooks |
| 0.2 | 2026-12-14 | requirements-engineer | Evidence tags carried into the description cells |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
