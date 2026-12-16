# CN-4K power intent

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-POWER-INTENT | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Inputs:** CLIENTNPUIP-PR-POWER-STATES (states and latencies), CLIENTNPUIP-PR-PPA-BUDGET (idle, retention and off trees), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-MICROARCH-SPEC (sub-block domains).

## 1. Power domains

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 0.75 | D0-active, D0-idle, Retention, Off | No | — | — | BLK-pmu | REQ-PWR-005, REQ-IF-004 |
| PD_CORE | VDD_CORE | 0.75 | D0-active, D0-idle | Yes | clamp 0 on every output into PD_AON and PD_RET | none | BLK-mac-array, BLK-nonlinear, BLK-dma, BLK-ctrl, BLK-debug | REQ-PWR-003, REQ-PWR-005, REQ-CLK-003 |
| PD_RET | VDD_RET | 0.75 | D0-active, D0-idle, Retention | Yes | clamp 0 on every output into PD_AON | 64 KiB SRAM bank held in its retention mode, periphery off | BLK-sram | REQ-PWR-004, REQ-MEM-001 |
| PD_PILOT | VDD_PILOT | 1.8 | Active (pilot), Clock-stopped (pilot) | No | — | — | BLK-pilot-io | REQ-PWR-006, REQ-PWR-008 |

- Production voltages are the 5 nm-class nominal of 0.75 V [A1]; the pilot runs at the Sky130 core supply of 1.8 V [S2].
- PD_CORE retains nothing in hardware: before Retention the control-processor firmware saves the context and descriptor state to the retained bank (the 30 µs "save context" step of the PPA budget [S1]), so no flop needs a balloon latch; the UPF draft therefore names an empty retention set for PD_CORE.
- BLK-sram spans two domains: its 1984 KiB of main banks and arbiter sub-blocks switch with PD_CORE, and its 64 KiB retained bank is PD_RET (CLIENTNPUIP-AP-MICROARCH-SPEC). The UPF draft tool places each block in one domain, so the table lists BLK-sram under PD_RET only; S6 splits `u_sram` into the two instances [A2].
- The pilot has no power gating: Tiny Tapeout supplies one always-on 1.8 V rail, and Clock-stopped (pilot) is reached by stopping clk_pilot (REQ-PWR-008) [S2].

## 2. Sequences

- D0-active to D0-idle (at most 5 µs [S1]): BLK-pmu sees every block idle, gates clk_core per block through the integrated clock gates; supplies stay on.
- D0-idle to Retention (at most 100 µs [S1]): firmware drains BLK-dma, saves context to the retained bank, then BLK-pmu asserts PD_CORE isolation, opens the PD_CORE switches, puts the retained bank into retention mode and isolates PD_RET's outputs.
- Retention to D0-active (at most 200 µs [S1]): BLK-pmu closes the PD_CORE switches, waits for the supply, releases rst_core_n and rst_fabric_n, wakes the retained bank, removes isolation; firmware restores context.
- To and from Off (at most 100 µs and 2000 µs [S1]): as Retention, plus PD_RET switched off; exit reloads and re-authenticates firmware (REQ-SEC-003).
- Each request arrives on the request and acknowledge handshake of REQ-IF-004 and is acknowledged only when the sequence completes.

## 3. UPF draft

`constraints/upf/top.upf` is written from the table above by `upf_draft.py` (low-power-upf skill): one `create_power_domain` per domain with PD_AON as the top domain, a switched supply and `create_power_switch` for PD_CORE and PD_RET, and `set_isolation` and `set_retention` for both switchable domains. It is a draft for S6; instance paths, switch cells and control nets are confirmed against the RTL.

## Sources

- [S1] Project files `docs/product-research/requirements/power-states.md` (CLIENTNPUIP-PR-POWER-STATES) and `ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): D0-active, D0-idle, Retention and Off with entry and exit limits of 5, 10, 100, 200, 100 and 2000 µs; retained 64 KiB; context save of 30 µs.
- [S2] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PWR-006 1.8 V pilot core supply; REQ-PWR-008 pilot clock stop.
- [S3] IEEE 1801 Unified Power Format, https://standards.ieee.org/ieee/1801/7347/.

## Assumptions

- [A1] Nominal core voltage of 0.75 V for a 5 nm-class node; licensees set their own value [S3].
- [A2] One power-domain row per block is the UPF draft tool's rule; the sub-block table carries the true split.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power-domain split from the power states: four domains, two switchable |
