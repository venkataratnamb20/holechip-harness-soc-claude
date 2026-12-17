# Power intent: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-POWER-INTENT | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** edge-llm-m2 NPU, production die (DP-02) and Sky130 pilot tile
**Inputs:** `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen at G2), `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen), `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (EDGELLMM2-AP-MICROARCH-SPEC)
**UPF:** `constraints/upf/top.upf` (production die) and `constraints/upf/pilot.upf` (pilot die), drafted from the tables below with `upf_draft.py`

## 1. Power domains

The production die has three domains, because the power states need two switches [S1]: in D3hot-standby the NPU and its SRAM are power-gated, and so is the LPDDR4X controller and PHY, while the DRAM keeps the model in self-refresh behind IO-retention cells on its CKE and RESET_n pins; the control, host-link and power-manager logic stays on. Gating the DDR controller removes its leakage from the 150 mW standby budget, whose always-on and PCIe leaf is 40 mW [S3] [A3]. Voltages in the table are the production core supplies [A1]. The pilot die is described in section 4.

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 0.8 | D0-active (peak), D0-active (decode), D0-idle, D3hot-standby | No | — | — | BLK-ctrl, BLK-host-if | REQ-PWR-003, REQ-PWR-004 |
| PD_NPU | VDD_NPU | 0.8 | D0-active (peak), D0-active (decode), D0-idle | Yes | clamp 0 on every PD_NPU output into PD_AON and PD_DDR, cells powered by VDD_AON | none: firmware saves the NPU context to DRAM before power-off and restores it after power-up | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma | REQ-PWR-001, REQ-PWR-002, REQ-PWR-004 |
| PD_DDR | VDD_DDR | 0.8 | D0-active (peak), D0-active (decode), D0-idle | Yes | clamp 0 on every PD_DDR output into PD_AON, cells powered by VDD_AON; io-retention: BLK-ddr-ctrl/lpddr_cke, BLK-ddr-ctrl/lpddr_reset_n | none: the DRAM keeps the model in self-refresh; firmware restores the controller's configuration and training values from BLK-ctrl memory after power-up | BLK-ddr-ctrl | REQ-PWR-004, REQ-MEM-001 |

- D3cold-off appears in no row: every domain is off when the host removes the 3.3 V supply [S1].
- Retention `none` for PD_NPU: the frozen state definition puts the NPU context in DRAM during D3hot-standby [S1], so no retention flops or retention SRAM are needed; the weights stay in DRAM self-refresh.
- Retention `none` for PD_DDR: the controller holds no state that the DRAM needs while it self-refreshes; its mode registers and training values are kept by firmware in BLK-ctrl's memory (PD_AON) and written back on power-up. The two LPDDR4X pins that must not move while the domain is off are IO-retention exceptions: `lpddr_cke` stays low (self-refresh) and `lpddr_reset_n` stays high (a low would reset the DRAM and lose the model) [S2]. A blanket clamp 0 would pull RESET_n low.
- In D0-idle PD_NPU and PD_DDR stay powered with their clocks gated and the DRAM in self-refresh, as the state table requires for its 1 ms exit [S1].

## 2. Sequences

- **Power down (D0-idle to D3hot-standby):** BLK-ctrl drains the descriptor queues; firmware copies the NPU context (queue pointers and the KV-cache window) to DRAM through BLK-dma; `pd_npu_iso` asserts the clamps, `rst_npu_n` asserts, and `pd_npu_en` opens the PD_NPU switch; the power manager raises `sr_req` and BLK-ddr-ctrl puts the DRAM in self-refresh (CKE low) and returns `sr_ack`; `pd_ddr_ioret` latches CKE and RESET_n, `pd_ddr_iso` asserts, `rst_ddr_n` asserts and `pd_ddr_en` opens the PD_DDR switch; then the link enters L1.2 [S1].
- **Power up (D3hot-standby to D0-active):** the link returns to L0; `pd_ddr_en` closes the switch, the power manager waits for the supply, the LPDDR4X PLL locks, `rst_ddr_n` releases, `pd_ddr_iso` releases, firmware restores the controller's registers and training values, the controller drives CKE low itself, `pd_ddr_ioret` releases, and the controller leaves self-refresh; then `pd_npu_en` closes the PD_NPU switch, `rst_npu_n` releases on `clk_npu`, `pd_npu_iso` releases and firmware restores the NPU context [S1].
- The steps and their budgets are the Standby entry and exit latency trees of the PPA budget [S3]: the PD_DDR steps fit inside the 200 µs power-gate and 1,000 µs power-ramp leaves, which run both switches.

| Path | Blocks | States |
| --- | --- | --- |
| Doorbell to the control core | BLK-host-if, BLK-ctrl | D0-active (peak), D0-active (decode), D0-idle |
| Host D0 request and PCIe wake (PME) | BLK-host-if, BLK-ctrl | D3hot-standby |
| Thermal throttle loop | BLK-ctrl | D0-active (peak), D0-active (decode), D0-idle |
| Self-refresh request and acknowledge | BLK-ctrl, BLK-ddr-ctrl | D0-active (decode), D0-idle |

## 3. UPF draft

`constraints/upf/top.upf` was generated by `upf_draft.py` from the production table above: both switchable domains get a power switch and a default clamp-0 isolation strategy, and PD_DDR gets an IO-retention strategy with its own control signal for `lpddr_cke` and `lpddr_reset_n`. Instance paths (`u_<block>`) and control signals (`<domain>_en`, `_iso`, `_ioret`) are placeholders that S6 confirms against the RTL; the RTL's control nets are `pd_npu_en`, `pd_npu_iso`, `pd_ddr_en`, `pd_ddr_iso` and `pd_ddr_ioret` (`EDGELLMM2-AP-MICROARCH-SPEC`).

## 4. Pilot die

The pilot tile is a second die with one always-on 1.8 V core supply (VCCD) shared through the shuttle's straps, and the open shuttle flow offers no power switches [S4]; its pilot sub-blocks keep their production block IDs and sit in one always-on domain. `constraints/upf/pilot.upf` is drafted from this table with `upf_draft.py --pilot`.

| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_PILOT | VCCD | 1.8 | Run (pilot), Reset (pilot) | No | — | — | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-host-if, BLK-ctrl | REQ-PWR-008 |

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen): D0-active (peak), D0-active (decode), D0-idle (NPU clocks gated, SRAM powered, DRAM self-refresh, PCIe L1, 1 ms exit), D3hot-standby (NPU and SRAM power-gated, context saved to DRAM, DRAM self-refresh keeps the model, always-on logic and PCIe in L1.2), D3cold-off, Run (pilot) and Reset (pilot) at the 1.8 V core supply.
- [S2] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf, cited by `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES): self-refresh with CKE low; RESET_n low resets the device. Not pinned in this project's source pack.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): Retention power tree (150 mW: DRAM self-refresh 30, always-on logic and PCIe in L1.2 40, regulator quiescent 40 mW) and the Standby entry and exit latency trees (power-gate 200 µs, power ramp 1,000 µs).
- [S4] Tiny Tapeout and the sky130_fd_sc_hd library used by the TTSKY27a flow (ADR-0001): the shuttle tile is supplied from the shared VPWR and VGND straps without power switches; sky130_fd_sc_hd `dfxtp_1` and `dlxtp_1` cells pinned as `sky130-hd-dfxtp-1` and `sky130-hd-dlxtp-1` (characterised at 1.80 V), https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/main/cells/dlxtp/sky130_fd_sc_hd__dlxtp_1__tt_025C_1v80.lib.json, retrieved 2026-12-16.

## Assumptions

- [A1] Production core and always-on supplies at the 0.8 V nominal of a 16nm-class FinFET node (ADR-0006); the pilot core supply is the sky130 1.8 V of REQ-PWR-008.
- [A2] One UPF per synthesised top: `top.upf` for the production die and `pilot.upf` for the pilot tile.
- [A3] The LPDDR4X controller and PHY digital logic would leak a few tens of milliwatts at a 16nm-class node if left on in D3hot-standby, a large share of the 40 mW always-on leaf [S3]; the estimate is the RTL designer's, to be replaced by the PHY vendor's figures (RISK-026).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power intent: always-on and switchable NPU domains, shared by the die and the pilot tile (pilot without switches) |
| 0.2 | 2026-12-17 | rtl-designer | PD_DDR: the LPDDR4X controller and PHY power-gated in D3hot-standby with IO retention on CKE and RESET_n; Path table; pilot states and blocks moved to the pilot-die table PD_PILOT under section 4; `top.upf` and `pilot.upf` regenerated |
