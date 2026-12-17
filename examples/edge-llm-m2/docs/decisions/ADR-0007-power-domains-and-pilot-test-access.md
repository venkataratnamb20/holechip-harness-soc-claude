# ADR-0007: Three production power domains with IO retention on the DRAM pins; a separate always-on pilot domain; pilot scan entered by an unlocked pin command

- Status: Proposed
- Date: 2026-12-17 (first proposed 2026-12-16)
- Deciders: rtl-designer, dft-engineer, chief-architect; to be accepted by the example's product owner at G4
- Stage: S5
- Related: REQ-PWR-003, REQ-PWR-004, REQ-PWR-008, REQ-MEM-001, REQ-IF-004, REQ-IF-005, REQ-DBG-002, RISK-025, ADR-0004, ADR-0005

## Context

S5 must group the blocks into power domains and plan test access. The frozen power states power-gate the NPU and its SRAM in D3hot-standby, keep the model in DRAM self-refresh and leave the always-on logic and the PCIe link in L1.2, within a 150 mW standby budget whose always-on and PCIe leaf is 40 mW [S1] [S2]. The LPDDR4X controller and PHY are a 400 mW leaf of the active power tree [S2]; their leakage has no leaf of its own in the standby tree. A DRAM keeps its contents in self-refresh only while CKE stays low and RESET_n stays high [S3]. The pilot tile is a second die on one 1.8 V supply without power switches, with 8 input, 8 output and 8 bidirectional pins plus clock and reset, and no spare pins for a TAP [S1] [S4].

**Revision of 2026-12-17.** The first proposal kept the DDR controller in the always-on domain and described the pilot with the production domains labelled 0.8 V, because the UPF generator then refused a block in two domains; it also entered the pilot's test mode "through a pin command" that did not exist. The plugin now describes the pilot die in its own table and UPF (`upf_draft.py --pilot`), and the review found the controller's leakage unbudgeted in standby and the test-mode entry undefined. This revision splits the controller into its own switchable domain with IO retention on CKE and RESET_n, gives the pilot its own always-on domain, and defines the P.MODE command with an unlock.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Three production domains: PD_AON (control, host link), PD_NPU (array, engines, SRAM, DMA) and PD_DDR (LPDDR4X controller and PHY, with IO retention holding CKE low and RESET_n high); a separate always-on PD_PILOT for the pilot die; pilot scan after a two-nibble P.MODE unlock | Takes the controller's leakage out of the 150 mW standby budget; keeps the DRAM contents through gating; pilot described as built; no extra pilot pins | A second switch and an IO-retention strategy to sequence and verify (VP-019, VP-053); the restart must restore the DDR training values (RISK-025) | [S1] [S2] [S3] |
| B | Two production domains, controller always-on (the first proposal) | One switch | The controller and PHY leak in standby with no budget leaf for it; the pilot's states labelled with production voltages | [S2] |
| C | A domain per block on the die | Finer leakage control | More switches, sequencing and verification than the states need | [S1] |
| D (do nothing) | One always-on domain on the die | Simplest | Cannot meet the 150 mW D3hot-standby budget with the NPU and SRAM leaking 120 mW [S2] | [S2] |

## Decision

We choose option A, because it follows the power states with two switches, removes the controller's leakage from standby while the DRAM keeps the model behind two retained pins, describes the pilot die as it will be built, and gives the pilot a defined, unlock-protected test-mode entry with no extra pins.

## Consequences

- Positive: standby budget holds without a controller leakage leaf; the pilot UPF (`constraints/upf/pilot.upf`) checks the pilot's one domain; test mode cannot be entered by a single stray command; 0 extra pilot pins [S1] [S4].
- Negative and accepted trade-offs: the power-up sequence restores the controller's registers and training values from BLK-ctrl memory before CKE is released (RISK-025); no JTAG on the pilot; `P_PINMODE` is kept off the scan chain.
- Follow-ups: VP-019 (power-state transitions with both switches), VP-053 (DRAM contents through standby), VP-054 (pilot test-mode entry), VP-016 (read-back); the power-domain and scan rows of `EDGELLMM2-AP-DFT-PLAN`; sequences in `EDGELLMM2-AP-POWER-INTENT`.
- How to revisit: a power-state change that needs a third switch; a PHY whose vendor retention scheme differs from IO retention on CKE and RESET_n; a shuttle with more pins.

## Assumptions

- [A1] The production PHY can be powered down with its CKE and RESET_n pad drivers held by retention cells on the always-on supply, as the PHY's vendor documentation must confirm at S6 (RISK-026).

## Sources

- [S1] Project files `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen) and `interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): Retention power root 150 mW with DRAM self-refresh 30 mW and always-on logic and PCIe 40 mW; NPU and SRAM leakage 120 mW in the Idle tree; LPDDR4X controller and PHY 400 mW in the Power tree.
- [S3] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf, cited by `interfaces.md`: self-refresh with CKE low; RESET_n low resets the device. Not pinned in this project's source pack.
- [S4] raw.githubusercontent.com, "Tiny Tapeout ttsky-verilog-template src/project.v (module ports)", 2024, https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/project.v (accessed 2026-12-17; local copy docs/research/sources/tt-template-project-v.v, sha256 743b565c9529).
