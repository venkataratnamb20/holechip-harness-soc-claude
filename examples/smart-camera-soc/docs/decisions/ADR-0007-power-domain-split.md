# ADR-0007: Power domains on the PMIC rail groups, no flop retention, DDR3L pins held by IO retention

- Status: Proposed
- Date: 2026-12-16 (revised 2026-12-17 after the independent review)
- Deciders: rtl-designer, chief-architect; to be accepted by the user at G4
- Stage: S5
- Related: REQ-PWR-001, REQ-PWR-002, REQ-PWR-003, REQ-PWR-004, REQ-MEM-001, REQ-MEM-005, REQ-PERF-013, RISK-011, RISK-024

## Context

The frozen power states need everything on in Active, the media path and the NPU clock-gated in Idle, and only the always-on domain powered in Standby and Off, with DRAM in self-refresh in Standby [S1]. Standby is 88 % of the battery doorbell's daily energy, so its 25 mW budget is the lever (power-states.md, section 5) [S1]. The board has a PMIC with one enable per rail group (core, DRAM, always-on, IO), and the in-package DRAM keeps its VDD and VDDQ rails in Standby [S1].

The first draft (four domains, every switch fed from the always-on supply, a clamp 0 on every PD_SOC output) had two defects the independent review of 2026-12-16 found [S3]: a clamp 0 on the DDR3L RESET_n resets the self-refreshing DRAM and loses the Linux image, and the on-die switches drew the whole SoC's current from the small always-on rail instead of the PMIC's core rail.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Four domains as in the first draft: PD_AON always on; PD_SOC, PD_MEDIA and PD_NPU switched on die from the always-on rail; clamp 0 on every output | Simple UPF | RESET_n clamped low in Standby; switches on the wrong rail | [S1][S3] |
| B | Three domains: PD_AON, PD_SOC and one PD_ACCEL for the ISP, encoder and NPU | Fewer switches | NPU leakage cannot be cut while the camera records; same rail and RESET_n defects | [S1] |
| C | Option D with retention flops in PD_SOC so the CPU resumes without saving to DRAM | Faster resume | Retention flops cost area and standby leakage; resume already fits the 500 ms budget with the save to DRAM | [S1][S2] |
| D | Five domains on the rail groups: PD_AON on the always-on rail; PD_DDRIO, the DDR3L IO ring, on the DRAM rail; PD_SOC on the PMIC-switched core rail; PD_MEDIA and PD_NPU switched on die from the core rail; IO-retention latches on CKE and RESET_n powered from the DRAM rail; no retention flops | Matches the states and the rail groups; the DRAM stays in self-refresh with the logic die off; the NPU can be switched off while recording | One more always-on domain and its IO block (BLK-ddr-io); the UPF generator cannot express the core-rail switches, so `top.upf` carries three documented hand edits | [S1][S2] |

## Decision

We choose option D because it is the coarsest split the power states and the PMIC rail groups allow while keeping the NPU's leakage switchable and the DRAM contents safe in Standby, and the Standby budget leaves no room for retention-flop leakage.

## Consequences

- Positive: one always-on logic domain to verify; no retention flops; the IO ring has a powered home in Standby; the switches draw from the core rail.
- Negative and accepted trade-offs: resume from Standby restores the CPU context from DRAM and the DDR settings from the always-on SRAM; `top.upf` is drafted from the Supply notes of the Power-domain table with no hand edits (SMARTCAMERASOC-AP-POWER-INTENT, section 5); the DDR3L PHY must offer IO-retention cells on CKE and RESET_n (RISK-024).
- Follow-ups: UPF-aware simulation of every sequence (VP-019) and of the Standby IO retention (VP-043); the 22 nm supply voltage per domain once the library is chosen (RISK-015); IO retention as a selection criterion of the DDR3L PHY.
- How to revisit: a measured Standby-exit time above the 500 ms budget, a library whose leakage makes PD_SOC's off state unnecessary, or a PHY whose pad ring holds CKE and RESET_n by itself.

## Assumptions

- [A1] The 0.8 V supply of every 22 nm logic domain is an assumption until the library is chosen (SMARTCAMERASOC-AP-POWER-INTENT); DDR3L's 1.35 V is the DRAM rail.

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (SMARTCAMERASOC-PR-POWER-STATES): states, DRAM self-refresh in Standby with the DRAM rails kept, PMIC rail groups, 500 ms exit budget, 88 % of doorbell energy in Standby.
- [S2] Project file `docs/architecture-and-plan/micro-architecture/power-intent.md` (SMARTCAMERASOC-AP-POWER-INTENT): the Power-domain table, the IO-retention exceptions, the sequences and the UPF hand edits.
- [S3] Independent architecture review of this project, 2026-12-16, kept in the plugin repository at `evals/reports/phase2/architecture-review/smart-camera-soc.md`: finding G4-H5.
