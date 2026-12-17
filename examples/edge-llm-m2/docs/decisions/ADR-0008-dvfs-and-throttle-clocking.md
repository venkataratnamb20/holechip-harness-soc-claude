# ADR-0008: DVFS points and thermal throttle from one PLL through a glitch-free divider and a pulse-swallowing gate

- Status: Proposed
- Date: 2026-12-17
- Deciders: rtl-designer, chief-architect; to be accepted by the example's product owner at G4
- Stage: S5
- Related: REQ-CLK-001, REQ-PWR-002, REQ-REL-002, RISK-021, RISK-023, RISK-024, ADR-0007

## Context

The frozen power states define three NPU clock points: nominal 1.0 GHz for prefill and vision, a 0.5 GHz decode point that halves the NPU's dynamic power, and a throttle stepped down from 1.0 GHz until the junction is at or below 105 °C [S1]. The first S5 draft gave `clk_npu` a single fixed source, so neither the decode point nor the throttle had a mechanism (architecture review finding G4-H1). The decode point switches at every change between prefill and decode, so the switch must be fast and lose no data; the throttle must step without adding a timing corner to an array that already risks 1.0 GHz closure (RISK-023) [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | One PLL at 1000 MHz; a divide-by-2 flop and a glitch-free two-leg clock switch for the decode point; a 16-slot pulse-swallowing gate that removes k of every 16 edges for the throttle (k = 0 to 12); the loop in `pwr_mgr` raises k every 1 ms above `THERM_LIMIT` | Switch in about four slow-clock cycles; every remaining edge keeps the 1.0 GHz timing, so no new corner; one PLL | Swallowed edges give a non-uniform clock, so every crossing out of `clk_npu` must be a FIFO or handshake (already the rule); about 62.5 MHz granularity | [S1] [S2] [A1] |
| B | Relock the PLL to each frequency | Uniform clock at every point | Tens of microseconds of lost compute at every prefill-decode switch; the throttle steps also relock | [A1] |
| C | A second PLL at 500 MHz and a switch | Uniform decode clock | A second PLL's area and power; still needs a throttle mechanism | [A1] |
| D (do nothing) | Fixed 1.0 GHz; decode paced in firmware; throttle by stalling commands | No clock logic | Decode keeps the 1.0 GHz clock tree toggling, so the decode point's power saving is lost; stalls give a coarse, firmware-latency throttle | [S1] |

## Decision

We choose option A, because it implements all three frozen points on one PLL, switches in a few cycles with no runt pulse, and throttles without adding a timing corner; the crossings it needs are already in the CDC plan.

## Consequences

- Positive: the decode point and the throttle exist in RTL terms (`clk_gen` and `pwr_mgr` in BLK-ctrl, `CLK_CTRL`, `CLK_STATUS`, `THERM_LIMIT` and `THERM_STEP` in `EDGELLMM2-AP-REGISTER-MAP`); the KPI model's decode power at the frozen duty cycle stands without a new clock assumption.
- Negative and accepted trade-offs: frequency scaling only, no voltage scaling, because PD_NPU has one 0.8 V supply [S3]; throttle steps of 62.5 MHz [S2].
- Follow-ups: VP-048 (switch glitch-free over random switches; throttle loop coverage), VP-047 (STA at 1.0 GHz), the scan-mode forcing of the switch and gate in `EDGELLMM2-AP-DFT-PLAN`; CDC rows in `EDGELLMM2-AP-CLOCK-RESET`.
- How to revisit: a power-state change that adds voltage scaling, or silicon showing the throttle steps too coarse to hold the junction limit of REQ-REL-002.

## Assumptions

- [A1] A PLL relock takes tens of microseconds and a second PLL costs area and power of the same order as the first; typical of PLL IP at a 16nm-class node, to be confirmed with the IP vendor in S6.

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen): DVFS points nominal 1.0 GHz, decode 0.5 GHz, throttle stepped down from 1.0 GHz to hold the junction at or below 105 °C.
- [S2] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (EDGELLMM2-AP-CLOCK-RESET): section 4, the divide-by-2 and glitch-free switch, the 16-slot throttle (steps of 62.5 MHz) and its crossings.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/power-intent.md` (EDGELLMM2-AP-POWER-INTENT): PD_NPU on VDD_NPU at 0.8 V.
