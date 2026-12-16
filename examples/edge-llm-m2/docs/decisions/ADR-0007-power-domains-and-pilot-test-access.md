# ADR-0007: Two power domains shared by die and pilot; pilot scan through shared pins without a TAP

- Status: Proposed
- Date: 2026-12-16
- Deciders: rtl-designer, dft-engineer, chief-architect; to be accepted by the example's product owner at G4
- Stage: S5
- Related: REQ-PWR-003, REQ-PWR-004, REQ-PWR-008, REQ-IF-004, REQ-IF-005, REQ-DBG-002, ADR-0004, ADR-0005

## Context

S5 must group the blocks into power domains and plan test access. The frozen power states power-gate the NPU and its SRAM in D3hot-standby while the control, host-link and DRAM-controller logic stays on [S1]. The pilot tile runs on one 1.8 V supply without power switches and has only 8 input, 8 output and 8 bidirectional pins plus clock and reset [S1]. The harness's UPF generator allows each block in one domain only [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Two domains (PD_AON, PD_NPU) shared by die and pilot; pilot implements both on VCCD without a switch; pilot scan through three shared pins in test mode, no TAP | Same RTL partition in both designs; no extra pilot pins; matches the states exactly | The pilot's domains are nominal only; no JTAG on the pilot | [S1] [A1] |
| B | A third, pilot-only domain | Explicit pilot supply | Each block would sit in two domains, which the generator refuses [A1] | [A1] |
| C | A domain per block on the die | Finer leakage control | More switches, sequencing and verification than the states need | [S1] |
| D (do nothing) | One always-on domain on the die | Simplest | Cannot meet the 150 mW D3hot-standby budget with the NPU and SRAM leaking [S2] | [S2] |

## Decision

We choose option A, because it follows the power states with a single switch, keeps one RTL partition for the pilot and the die, and costs the pilot no extra pins; the pilot's test access is scan in test mode plus the read-back command of REQ-DBG-002.

## Consequences

- Positive: one UPF partition; the pilot proves the same RTL hierarchy; 0 extra pilot pins [S1].
- Negative and accepted trade-offs: no JTAG on the pilot; the production UPF and the pilot UPF are derived in S6 from one draft.
- Follow-ups: VP-019 (power-state transitions), VP-016 (read-back), the scan rows of `EDGELLMM2-AP-DFT-PLAN`.
- How to revisit: a power-state change that needs a second switch, or a shuttle with more pins.

## Assumptions

- [A1] `skills/low-power-upf/scripts/upf_draft.py` rejects a block listed in two domains (rule `block-twice`), observed on 2026-12-16 when a pilot domain was tried.

## Sources

- [S1] Project files `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen) and `interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): Retention power root 150 mW; NPU and SRAM leakage 120 mW in the Idle tree.
