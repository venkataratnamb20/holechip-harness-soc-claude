# Power states: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-POWER-STATES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Integration:** AVS-1 sits in a windscreen camera module powered by an external safety PMIC and woken over CAN-FD; the vehicle's network management decides when the camera runs. **Numbers from:** `ppa-budget.md` (power and transition trees) [S1]; requirements in `srs.md` [S2].

## 1. Production device states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D-Active | Full pipeline on WL-03 at 30 frames/s: camera, image pipeline, CNN engine, CPUs, safety island and LPDDR4X on; typical silicon at 25 °C (worst case at 125 °C junction is 2500 mW [S1]) | 2000 [S1] | mW | — | — | — | REQ-PWR-002, REQ-PWR-001 |
| D-Idle | Pipeline paused and camera stream stopped; CNN engine clock-gated; CPUs idle; safety island running; LPDDR4X active with networks resident in 2 GB of DRAM [S2] | 800 [S1] | mW | <= 35 ms [S1] | <= 120 ms [S1] | Function-enable message on CAN-FD or Ethernet; safety-island timer | REQ-PWR-003 |
| D-Standby | Application domains power-gated; LPDDR4X in self-refresh keeping firmware and networks; safety island at reduced clock; CAN wake logic on | 100 [S1] | mW | <= 20 ms [S1] | <= 150 ms [S1] | CAN-FD wake frame; wake pin from the PMIC | REQ-PWR-004, REQ-PWR-007 |
| D-Off | All supplies off at the PMIC; nothing retained | 0 [A1] | mW | <= 20 ms [S1] | <= 500 ms [S1] | Ignition or PMIC power-on | REQ-PWR-008 |
| D-Safe | Safe state after a detected fault: no new object or lane list, last list marked invalid, error output pin asserted, safety island running diagnosis; CNN engine and image pipeline stopped | 800 [S1][A2] | mW | <= 10 ms [S1] | <= 500 ms [S1] | Safety-island release after diagnosis, or power cycle through D-Off | REQ-SAF-007, REQ-SAF-008 |

## 2. Pilot tile states

| State | Description | Power | Unit | Entry latency | Exit latency | Wake sources | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Active (pilot) | WL-12 streaming at 25 MHz [S2]; MAC lanes, lockstep shadow, buffers and control switching | 20 [S1] | mW | — | — | — | REQ-PWR-005 |
| Clock stopped (pilot) | Devkit stops the tile clock; buffers keep their contents; leakage only | 1 [S1] | mW | <= 1 cycle [A3] | <= 1 cycle [A3] | Devkit restarts the clock | REQ-PWR-006 |

## 3. Host mapping

| Vehicle network-management state | AVS-1 state | Note |
| --- | --- | --- |
| Bus sleep, vehicle parked | D-Off, or D-Standby when the vehicle keeps the camera warm | Standby costs 100 mW [S1]; the PMIC chooses |
| Network active, function off | D-Idle | Networks resident; resume within 120 ms [S1] |
| Function active (driving) | D-Active | 30 frames/s [S2] object and lane lists |
| Fault detected | D-Safe | The vehicle's ADAS degrades to driver control and warns the driver |

## 4. Transitions

- D-Off → D-Active: cold boot of at most 500 ms [S1], including secure boot (REQ-SEC-001) and start-up self-test of at most 50 ms (REQ-SAF-012).
- D-Active → D-Idle → D-Active: at most 35 ms to enter and 120 ms to the first valid list [S1].
- D-Active or D-Idle → D-Standby → D-Active: at most 20 ms to enter and 150 ms to the first valid list [S1]; the woken domains run their self-test again.
- Any state → D-Safe: at most 10 ms from the fault [S1] (REQ-SAF-007); D-Safe → D-Active only after the safety island's diagnosis clears the fault or after a power cycle.

## 5. Duty-cycle average power

Over a driving hour with the function active 95% [A4] of the time and paused 5% [A4]: 0.95 × 2000 + 0.05 × 800 = 1940 mW typical average [S1][A4]. Parked with the camera in D-Standby: 100 mW [S1], a load the vehicle's quiescent-current budget must accept, else the PMIC uses D-Off.

## 6. DVFS operating points

One operating point in the MVP: the CNN engine, CPUs and image pipeline run at fixed nominal clocks set in S4 [A5]; no voltage or frequency scaling. The 2500 mW worst-case budget [S1] already assumes the 125 °C junction corner.

## 7. Platform hooks

- **Safety PMIC:** SPI question-and-answer watchdog (REQ-IF-006); a missed answer resets the SoC.
- **Wake:** CAN-FD wake frame decoded by the always-on CAN logic in D-Standby (REQ-IF-002).
- **Error output pin:** asserted in D-Safe (REQ-SAF-008), read by the PMIC or the vehicle ECU.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: roots of Typical power (2000 mW), Power (2500 mW), Idle power (800 mW), Standby power (100 mW), Idle entry (35 ms) and exit (120 ms), Standby entry (20 ms) and exit (150 ms), Cold boot (500 ms), Safe state entry (10 ms); pilot Power (20 mW) and Idle power (1 mW).
- [S2] Project file `docs/product-research/requirements/srs.md`, version 0.2: REQ-MEM-004 (2 GB LPDDR4X), REQ-CLK-001 (pilot at 25 MHz), REQ-PERF-001 (30 frames/s).

## Assumptions

- [A1] D-Off draws no SoC power because the PMIC removes every supply; the PMIC's own quiescent current is outside the SoC.
- [A2] D-Safe draws at most the D-Idle budget: the engine and pipeline are stopped while the CPUs and safety island run diagnosis.
- [A3] Pilot clock stop and restart take effect within one cycle because the devkit gates the clock outside the tile.
- [A4] Driving duty cycle: function active 95% and paused 5% of a driving hour; product-team estimate for the average-power figure only.
- [A5] No DVFS in the MVP: one operating point keeps the safety analysis and timing closure simple; S4 sets the clocks.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: five production states, two pilot states, transitions and duty-cycle average from the PPA budget |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
