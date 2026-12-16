# ADR-0007: Four power domains, no flop retention

- Status: Proposed
- Date: 2026-12-16
- Deciders: rtl-designer, chief-architect; to be accepted by the user at G4
- Stage: S5
- Related: REQ-PWR-001, REQ-PWR-002, REQ-PWR-003, REQ-PWR-004, REQ-MEM-005, REQ-PERF-013, RISK-011

## Context

The frozen power states need everything on in Active, the media path and the NPU clock-gated in Idle, and only the always-on domain powered in Standby and Off, with DRAM in self-refresh in Standby [S1]. Standby is 88 % of the battery doorbell's daily energy, so its 25 mW budget is the lever (power-states.md, section 5) [S1]. The power intent must say which blocks switch together and what survives.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Four domains: PD_AON always on; PD_SOC, PD_MEDIA and PD_NPU switchable; contexts rebuilt from DRAM or the always-on SRAM, no retention flops | Matches the states; NPU can be switched off while recording without detection; no retention-flop area | One more switch and isolation set than option B | [S1][S2] |
| B | Three domains: PD_AON, PD_SOC and one PD_ACCEL for the ISP, encoder and NPU | Fewer switches | NPU leakage cannot be cut while the camera records | [S1] |
| C | Option A with retention flops in PD_SOC so the CPU resumes without saving to DRAM | Faster resume | Retention flops cost area and standby leakage; resume already fits the 500 ms budget with the save to DRAM | [S1][S2] |

## Decision

We choose option A because it is the coarsest split the power states allow while keeping the NPU's leakage switchable, and the Standby budget leaves no room for retention-flop leakage.

## Consequences

- Positive: one always-on domain to verify; no retention cells; the UPF draft is simple (`constraints/upf/top.upf`).
- Negative and accepted trade-offs: resume from Standby restores the CPU context from DRAM and the DDR settings from the always-on SRAM; the IO retention of the DDR3L CKE and RESET_n pins becomes a sign-off item.
- Follow-ups: UPF-aware simulation of every sequence (VP-019); the 22 nm supply voltage per domain once the library is chosen (RISK-015).
- How to revisit: a measured Standby-exit time above the 500 ms budget, or a library whose leakage makes PD_SOC's off state unnecessary.

## Assumptions

- [A1] The 0.8 V supply of every 22 nm domain is an assumption until the library is chosen (SMARTCAMERASOC-AP-POWER-INTENT).

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (SMARTCAMERASOC-PR-POWER-STATES): states, DRAM self-refresh in Standby, 500 ms exit budget, 88 % of doorbell energy in Standby.
- [S2] Project file `docs/architecture-and-plan/micro-architecture/power-intent.md` (SMARTCAMERASOC-AP-POWER-INTENT): the Power-domain table and sequences.
