# ADR-0009: Power-domain split and pilot test access

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect with the rtl-designer and the dft-engineer; to be accepted by the example's product owner at G4
- Stage: S5
- Related: REQ-PWR-003, REQ-PWR-004, REQ-PWR-010, REQ-SEC-003, REQ-SEC-008, REQ-DBG-002, REQ-IF-010, ADR-0001, ADR-0006, ADR-0007, RISK-007

## Context

The S3 power states keep different parts of SIM-1 powered: Listening keeps the NPU, the bus, the NVM and the SRAM with the application core off; Sleep keeps only the always-on logic and a 16 KB retention bank within a 3.0 µW budget [S1]. The secure domain holds keys. The pilot has only the Tiny Tapeout pins (REQ-IF-010) and 8,723 µm² of area headroom [S1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Nine domains: always-on, IO, system, SRAM, application core, NPU, radio, secure and pilot; switchable domains keep no retention flops, state lives only in the 16 KB retention bank; the secure domain reboots from ROM | Matches every power state; one retention mechanism; no key survives a power-down | Wake restores state in firmware; the secure core reboots on every Run entry | `power-intent.md` |
| B | Three domains (always-on, core, radio) with retention flops in the core | Fewer switches and isolation cells | Cannot keep the NPU on with the core off (Listening); retention flops leak in Sleep | [S1] |
| C | Pilot with an IEEE 1149.1 TAP on four bidirectional pins | Standard test access | Takes pins from the byte stream and area from the 8,723 µm² headroom | REQ-IF-010 |
| D | Pilot scan on three shared pins under a test-mode command, no TAP | No extra pins; about 3,300 µm² of scan multiplexers | No JTAG on the pilot | `dft-plan.md` |

## Decision

We choose A for the production power intent and D for the pilot's test access. A follows the power states without retention flops, and zeroing the secure domain on power-down keeps keys out of switchable logic (REQ-SEC-003). D keeps the byte stream intact and fits the headroom; the production die carries the JTAG TAP behind the cJTAG port.

## Consequences

- Positive: `constraints/upf/top.upf` has one switch, isolation and empty retention list per switchable domain; secure-domain power-down is a security feature, not a risk.
- Negative and accepted trade-offs: secure services after a wake wait for the secure core's ROM restart; the pilot has no JTAG, although the harness's DFT check asks for a JTAG row (`dft-plan.md` puts it on the production die).
- Follow-ups: S6 narrows PD_SRAM's retention to the 16 KB bank and moves PD_PILOT into the pilot's own design files; S8 inserts the pilot scan chain; RISK-007 is re-checked after pilot synthesis.
- How to revisit: a measured secure-core restart that breaks a latency budget of the power-state transitions, or a pilot synthesis result above the 43,286 µm² of usable cells [S1].

## Sources

- [S1] Project files `docs/product-research/requirements/power-states.md` and `ppa-budget.md` (SECUREIOTMCU-PR-POWER-STATES, SECUREIOTMCU-PR-PPA-BUDGET): states, the 3.0 µW sleep budget, the 16 KB retention bank, the pilot-area headroom of 8,723 µm².
