# CN-4K power intent

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-POWER-INTENT | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** CLIENTNPUIP-PR-POWER-STATES (states and latencies), CLIENTNPUIP-PR-PPA-BUDGET (idle, retention and off trees), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block and Partition tables), CLIENTNPUIP-AP-MICROARCH-SPEC (sub-block domains and ports).

## 1. Power domains

The production die has three domains; each block sits in exactly one of them.

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 0.75 | D0-active, D0-idle, Retention, Off | No | — | — | BLK-pmu | REQ-PWR-005, REQ-IF-004 |
| PD_CORE | VDD_CORE | 0.75 | D0-active, D0-idle | Yes | clamp 0 on every output into PD_AON and PD_RET; clamp1: BLK-mac-array/idle, BLK-nonlinear/idle, BLK-sram/idle, BLK-dma/idle, BLK-ctrl/idle, BLK-debug/idle | none (context saved to BLK-ret-sram by firmware before Retention) | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-ctrl, BLK-debug | REQ-PWR-003, REQ-PWR-005, REQ-CLK-003 |
| PD_RET | VDD_RET | 0.75 | D0-active, D0-idle, Retention | Yes | clamp 0 on every output into PD_CORE | 64 KiB SRAM bank held in its retention mode, periphery off | BLK-ret-sram | REQ-PWR-004, REQ-MEM-001 |

- **Voltages.** Production runs at the 5 nm-class nominal of 0.75 V [A1].
- **PD_CORE retains nothing in hardware.** Before Retention the control-processor firmware saves the context and descriptor state to the retained bank (the 30 µs "save context" step of the PPA budget [S1]), so no flop needs a balloon latch.
- **One domain per block.** The 1984 KiB of main SRAM (BLK-sram) switch off with PD_CORE, and only BLK-ret-sram's 64 KiB stay in PD_RET, as the Retention state asks [S1]. Version 0.1 had put all 2048 KiB in PD_RET.
- **Idle flags clamp to 1.** The six idle flags into BLK-pmu clamp to 1, so BLK-pmu reads a powered-down block as idle; every other PD_CORE output clamps to 0, which deasserts valid on the retained bank's request port.
- **Leakage.** The retained bank's retention leakage (0.3 mW) and the always-on logic's (0.1 mW) fit the 0.5 mW Retention cap with its 0.1 mW margin (CLIENTNPUIP-AP-BLOCK-BUDGET) [S1].

## 2. Paths that work in low-power states

| Path | Blocks | States |
| --- | --- | --- |
| Doorbell wake from Retention: AXI4-Lite write, always-on decode, wake latch and the wake sequence | BLK-pmu | Retention |
| Register access answered with SLVERR while PD_CORE is off, so the host bus never hangs | BLK-pmu | Retention, Off |
| Doorbell wake from D0-idle and dispatch of the context's ring | BLK-pmu, BLK-ctrl | D0-active, D0-idle |
| Retained firmware, descriptors and saved context | BLK-ret-sram | Retention |
| SoC power-state request and acknowledge handshake | BLK-pmu | D0-active, D0-idle, Retention, Off |

- **Doorbells and register access.** The AXI4-Lite subordinate that decodes the doorbells is BLK-pmu's always-on front end, so a host doorbell reaches the wake latch in every state. Version 0.1 had the decode in PD_CORE, where Retention isolated it.
- **The wake path** starts the Retention exit, and the doorbell is replayed to BLK-ctrl once PD_CORE is on.

## 3. Sequences

- **D0-active to D0-idle** (at most 5 µs [S1]): BLK-pmu sees every block idle and gates clk_core per block through the integrated clock gates; the supplies stay on.
- **D0-idle to Retention** (at most 100 µs [S1]):
  1. Firmware drains BLK-dma and saves context to BLK-ret-sram.
  2. BLK-pmu asserts PD_CORE isolation and opens the PD_CORE switches.
  3. BLK-pmu puts the retained bank into retention mode with its periphery off and isolates PD_RET's outputs.
- **Retention to D0-active** (at most 200 µs [S1]):
  1. A doorbell or a power request sets the wake latch.
  2. BLK-pmu closes the PD_CORE switches, waits for the supply and wakes the retained bank.
  3. BLK-pmu releases rst_core_n, rst_fabric_n and rst_cpu_n (the authenticated firmware is still in the retained bank) and removes isolation.
  4. Firmware restores context, and the latched doorbell is replayed.
- **To and from Off** (at most 100 µs and 2000 µs [S1]): as Retention, with PD_RET switched off too. On exit, the SoC root of trust re-authenticates the image (FW_AUTH), and FW.BOOT copies it into BLK-ret-sram before rst_cpu_n is released (REQ-SEC-003, ADR-0008).
- **Handshake.** Each request arrives on the request and acknowledge handshake of REQ-IF-004, and is acknowledged only when its sequence completes.

## 4. Pilot die

| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_PILOT | VDD_PILOT | 1.8 | Active (pilot), Clock-stopped (pilot) | No | — | — | BLK-pilot-io, BLK-mac-array, BLK-nonlinear | REQ-PWR-006, REQ-PWR-008 |

- **One rail, no gating.** The pilot die has no power gating: Tiny Tapeout supplies one always-on 1.8 V rail [S2].
- **Clock-stopped.** Clock-stopped (pilot) is reached by stopping clk_pilot (REQ-PWR-008).
- **Blocks.** PD_PILOT holds BLK-pilot-io and the pilot sub-blocks of BLK-mac-array (pilot_tile) and BLK-nonlinear (pilot_nl).

## 5. UPF drafts

- **`constraints/upf/top.upf`** (production die) is written from the Power-domain table above by `upf_draft.py` (low-power-upf skill), with PD_AON as the top domain. It holds:
  - one `create_power_domain` per domain;
  - a switched supply and `create_power_switch` for PD_CORE and PD_RET;
  - the domain-wide `set_isolation` strategies, plus the clamp-1 strategy for the six idle flags;
  - `set_retention` for PD_RET.
- **`constraints/upf/pilot.upf`** (pilot die) is written from the pilot-die table by `upf_draft.py --pilot`.
- Both are drafts for S6: instance paths, switch cells and control nets are confirmed against the RTL.

## Sources

- [S1] Project files `docs/product-research/requirements/power-states.md` (CLIENTNPUIP-PR-POWER-STATES) and `ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): D0-active, D0-idle, Retention and Off with entry and exit limits of 5, 10, 100, 200, 100 and 2000 µs; Retention keeps only 64 KiB of SRAM; context save of 30 µs; Retention power 0.5 mW with 0.1 mW margin, of which 0.3 mW for the retained SRAM and 0.1 mW for the always-on wake logic.
- [S2] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PWR-006 1.8 V pilot core supply; REQ-PWR-008 pilot clock stop.
- [S3] IEEE 1801 Unified Power Format, https://standards.ieee.org/ieee/1801/7347/.

## Assumptions

- [A1] Nominal core voltage of 0.75 V for a 5 nm-class node; licensees set their own value [S3].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power-domain split from the power states: four domains, two switchable |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: BLK-sram's main banks move to PD_CORE and the 64 KiB retained bank becomes BLK-ret-sram in PD_RET; the doorbell decode moves into the always-on BLK-pmu with a Path table for the Retention wake; the idle flags clamp to 1; PD_PILOT moves to the pilot-die table and `pilot.upf`; Off exit re-authenticates firmware through FW.BOOT |
