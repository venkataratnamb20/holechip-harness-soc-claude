# AVS-1 power intent

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-POWER-INTENT | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** `docs/product-research/requirements/power-states.md` (device states, frozen at G2), ADASVISIONSOC-AP-ARCHITECTURE-SPEC (blocks), ADASVISIONSOC-AP-MICROARCH-SPEC
**UPF:** `constraints/upf/top.upf` (production die), drafted from the Power-domain table with `upf_draft.py`; `constraints/upf/pilot.upf` (pilot die), drafted from the Pilot power-domain table with `upf_draft.py --pilot`

## 1. Power domains

The production SoC has three domains, following the S3 states and no finer [S1]: an always-on domain that keeps the vehicle interfaces, the safety island with its own memory and always-on bus, and the LPDDR4X self-refresh alive in D-Standby; a switchable main domain for the application side; and a switchable CNN-engine domain that is powered only in D-Active and D-Idle (clock-gated in D-Idle) [S1]. The 16 nm core voltage is 0.8 V on every production domain [A1].

| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_AON | VDD_AON | 0.8 | D-Active, D-Idle, D-Standby, D-Safe | No | — | — | BLK-sys-ctrl, BLK-can, BLK-safety-island, BLK-aon-bus, BLK-periph, BLK-ddr, BLK-io-ring | REQ-PWR-004, REQ-PWR-007, REQ-SAF-008, REQ-SAF-009 |
| PD_MAIN | VDD_MAIN | 0.8 | D-Active, D-Idle, D-Safe | Yes | clamp 0 on every output into PD_AON: the crossbar's always-on bus port reads as idle, its AXI port to LPDDR4X as no request, its error and interrupt lines as no event | none: boot configuration and firmware are re-read from the self-refreshed LPDDR4X image and the OTP on wake, inside the 150 ms standby-exit budget | BLK-cpu, BLK-noc, BLK-isp, BLK-csi2, BLK-eth, BLK-ospi, BLK-security, BLK-debug, BLK-sram | REQ-PWR-003, REQ-PWR-004, REQ-PWR-007 |
| PD_CNN | VDD_CNN | 0.8 | D-Active, D-Idle | Yes | clamp 0 on every output into PD_MAIN and PD_AON: no AXI request, no write to the SRAM, no interrupt, no error; the safety island masks the engine's error lines while PD_CNN is off | none: weights and activations are reloaded from LPDDR4X for every frame and the vector-DSP program from the boot image | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety | REQ-PWR-001, REQ-PWR-003 |

- D-Off appears in no row: the PMIC removes every supply [S1].
- D-Safe keeps PD_AON and PD_MAIN on for diagnosis and turns PD_CNN off, which also stops the engine from publishing lists (REQ-SAF-008) [S1].
- The safety island's 96 KiB of memory is its own tightly coupled memory inside BLK-safety-island in PD_AON, not part of the shared SRAM in PD_MAIN, so the island keeps its code and data in D-Standby [S2].
- Every interface from a switchable domain into the always-on domain is isolated: the crossbar's second manager port on the always-on bus, its AXI port into the LPDDR4X controller, its APB port to the pad configuration, and every error and interrupt line. No PD_AON block depends on a PD_MAIN block in D-Standby (Path table below).

## 2. Sequences

- D-Active to D-Idle: finish the frame, drain the CNN DMA, gate clk_cnn; PD_CNN stays powered, within the 35 ms idle-entry budget [S1].
- D-Idle or D-Active to D-Standby: stop the pipeline and the camera, flush state to LPDDR4X, put LPDDR4X into self-refresh (`sr_req`, `sr_ack`), then for PD_CNN and PD_MAIN assert isolation and open the switches; BLK-sys-ctrl moves clk_safe and clk_per to the 25 MHz reference and stops PLL_SYS (ADASVISIONSOC-AP-CLOCK-RESET); within the 20 ms standby-entry budget [S1].
- D-Standby to D-Active: on a CAN wake frame or the PMIC wake pin, lock PLL_SYS, move clk_safe and clk_per back, close the PD_MAIN switch, wait for the supply, release rst_sys_n and the others in the order of ADASVISIONSOC-AP-CLOCK-RESET, release isolation, exit self-refresh, re-check the retained image, self-test the woken domains, then power PD_CNN the same way and reload the vector-DSP program; within the 150 ms standby-exit budget [S1].
- Any state to D-Safe: the safety island stops the engine (`engine_stop`), writes the power controller over the always-on bus to hold rst_cnn_n, isolate and switch off PD_CNN, invalidates the last list and asserts the error pin, within the 10 ms safe-state budget [S1].
- Isolation clamps sit on the outputs of each switchable domain, powered by the always-on supply.

## 3. Paths that must work in low-power states

| Path | Blocks | States |
| --- | --- | --- |
| PMIC watchdog service by the safety island | BLK-safety-island, BLK-aon-bus, BLK-periph | D-Active, D-Idle, D-Standby, D-Safe |
| Safe-state error pin | BLK-safety-island, BLK-periph | D-Active, D-Idle, D-Standby, D-Safe |
| Island power-state and reset requests | BLK-safety-island, BLK-aon-bus, BLK-sys-ctrl | D-Active, D-Idle, D-Standby, D-Safe |
| Island CAN network management | BLK-safety-island, BLK-aon-bus, BLK-can | D-Active, D-Idle, D-Standby, D-Safe |
| CAN wake frame to the power controller | BLK-can, BLK-sys-ctrl | D-Standby |
| LPDDR4X self-refresh handshake | BLK-sys-ctrl, BLK-ddr | D-Standby |
| Clock and supply monitors to the island | BLK-sys-ctrl, BLK-safety-island | D-Active, D-Idle, D-Standby, D-Safe |

Every block of every path is in PD_AON, which is on in every state the paths name; `upf_draft.py --check` warns about any path that crosses a domain that is off.

## 4. Pilot die

The GF180MCU pilot tile is a separate die with a single always-on domain on its 5.0 V cell library [S3] [A2]; the open shuttle flow has no power switches, so it is not switchable. Its blocks carry the pilot sub-blocks of ADASVISIONSOC-AP-MICROARCH-SPEC (`pilot_mac_lanes`, `pilot_shadow_cmp`, `pilot_ecc_buffers`) and the stream interface.

| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PD_PILOT | VDD_PILOT | 5.0 | Active (pilot), Clock stopped (pilot) | No | — | — | BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety, BLK-sram | REQ-PWR-005, REQ-PWR-006 |

## 5. UPF drafts

`constraints/upf/top.upf` was generated by `upf_draft.py` from the Power-domain table and `constraints/upf/pilot.upf` by `upf_draft.py --pilot` from the Pilot power-domain table; `upf_draft.py --check` and `--pilot --check` report no errors. Instance paths (`u_<block>`) and control signals (`<domain>_en`, `_iso`) are confirmed against the RTL in S6.

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (ADASVISIONSOC-PR-POWER-STATES): states D-Active, D-Idle, D-Standby, D-Off, D-Safe, Active (pilot), Clock stopped (pilot); entry and exit budgets 35 ms, 120 ms, 20 ms, 150 ms, 10 ms and 500 ms; D-Standby keeps the safety island at reduced clock, the CAN wake logic and LPDDR4X self-refresh.
- [S2] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC): the safety island's 96 KiB TCM in the always-on domain; BLK-aon-bus.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET), technology anchors: the GF180MCU 7-track cell `gf180mcu_fd_sc_mcu7t5v0__nand2_1`.

## Assumptions

- [A1] 0.8 V nominal core voltage for the 16 nm automotive node of ADR-0002; the foundry kit sets the exact value and its corners in the deferred commercial track.
- [A2] The `5v0` in the pilot cell library's name marks its 5.0 V operating voltage [S3]; the Tiny Tapeout GF180 devkit supplies the tile.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First power-domain split from the S3 states: PD_AON, PD_MAIN, PD_CNN and the pilot's PD_PILOT; sequences |
| 0.2 | 2026-12-17 | rtl-designer | Rework for the G4 pre-review: BLK-aon-bus in PD_AON gives the safety island an always-on route to the PMIC SPI, CAN and the power controller; the island's memory is its own TCM in PD_AON; isolation stated for every interface into PD_AON; Path table; PD_PILOT moved to the Pilot power-domain table under section 4 with the pilot slices of BLK-cnn-array, BLK-cnn-safety and BLK-sram; `top.upf` and `pilot.upf` regenerated |
