# Clocks, resets and clock-domain crossings: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-CLOCK-RESET | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** edge-llm-m2 NPU, production die (DP-02) and Sky130 pilot tile
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (EDGELLMM2-AP-MICROARCH-SPEC: sub-block and port clocks), `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES)

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_npu | NPU PLL locked to the PCIe reference clock, then the glitch-free divide-by-1 or 2 switch and the 16-slot throttle of `clk_gen` in BLK-ctrl (section 4); 1000 MHz nominal, 500 MHz at the decode point [S1] [S3] | 1000 | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-ddr-ctrl, BLK-host-if, BLK-ctrl | REQ-CLK-001 |
| clk_pcie | PCIe PHY PIPE clock for Gen3 with a 32-bit PIPE [A1] | 250 | BLK-host-if | REQ-IF-001 |
| clk_ref | PCIe reference clock from the M.2 connector [A2] | 100 | BLK-host-if | REQ-IF-001 |
| clk_dfi | LPDDR4X PLL, DFI clock at a quarter of the 2133 MHz DRAM clock [S1] [A3] | 533.25 | BLK-ddr-ctrl | REQ-IF-003 |
| clk_osc | On-die always-on oscillator for the power manager, which must run while REFCLK is stopped in L1.2 [A4] | 25 | BLK-ctrl, BLK-ddr-ctrl, BLK-host-if | REQ-PWR-004 |
| clk_tck | JTAG TCK from the module test pads [S1] | 10 | BLK-ctrl | REQ-IF-004 |
| clk_pilot | Tiny Tapeout `clk` pin driven by the demo board [S1] | 20 | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-host-if, BLK-ctrl | REQ-CLK-002 |

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| por_n | por | Power-on reset detector on the always-on supply | — | BLK-ctrl, BLK-host-if, BLK-ddr-ctrl |
| rst_osc_n | async-assert-sync-deassert | por_n, released by a reset synchronizer | clk_osc | BLK-ctrl |
| rst_ctrl_n | async-assert-sync-deassert | por_n through the power manager, after the NPU PLL locks | clk_npu | BLK-ctrl |
| perst_sync_n | async-assert-sync-deassert | PCIe PERST# from the connector, or por_n | clk_pcie | BLK-host-if |
| rst_ddr_n | async-assert-sync-deassert | Power manager, after PD_DDR powers up, its isolation releases and the LPDDR4X PLL locks | clk_dfi | BLK-ddr-ctrl |
| rst_npu_n | async-assert-sync-deassert | Power manager, after PD_NPU powers up and isolation releases | clk_npu | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma |
| trst_n | async-assert-sync-deassert | por_n, released by a reset synchronizer | clk_tck | BLK-ctrl |
| rst_pilot_n | sync | Tiny Tapeout `rst_n` pin, synchronous to the pilot clock [S1] | clk_pilot | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-host-if, BLK-ctrl |

Release order on the production die: por_n, then rst_osc_n (power manager), rst_ctrl_n and rst_ddr_n once their PLLs lock, perst_sync_n when the host releases PERST#, and rst_npu_n last, each time PD_NPU powers up; rst_ddr_n also asserts before PD_DDR powers down and releases after it powers up again, while the IO-retention cells hold CKE and RESET_n (`EDGELLMM2-AP-POWER-INTENT`).

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_npu | clk_pcie | AXI requests and write data from the crossbar to the PCIe controller | async-fifo | BLK-host-if |
| clk_pcie | clk_npu | Inbound host requests and read data to the AXI and register ports | async-fifo | BLK-host-if |
| clk_npu | clk_pcie | MSI request from BLK-ctrl | pulse | BLK-host-if |
| clk_pcie | clk_osc | L1.2 entry request and CLKREQ# control | 2-flop | BLK-host-if |
| clk_osc | clk_pcie | Wake request (PME) from the power manager | pulse | BLK-host-if |
| clk_npu | clk_dfi | AXI requests and write data of the three ports to the LPDDR4X controller | async-fifo | BLK-ddr-ctrl |
| clk_dfi | clk_npu | Read data and write responses to the three ports | async-fifo | BLK-ddr-ctrl |
| clk_osc | clk_dfi | Self-refresh request | 2-flop | BLK-ddr-ctrl |
| clk_dfi | clk_osc | Self-refresh acknowledge | 2-flop | BLK-ddr-ctrl |
| clk_osc | clk_npu | Power-state commands: drain, clock-gate and context-save requests | handshake | BLK-ctrl |
| clk_npu | clk_osc | Drain done and idle status | 2-flop | BLK-ctrl |
| clk_osc | clk_npu | Temperature code and throttle level | handshake | BLK-ctrl |
| clk_tck | clk_npu | JTAG debug accesses to the control core and registers | handshake | BLK-ctrl |
| clk_npu | clk_tck | JTAG debug read data returned to the TAP | handshake | BLK-ctrl |
| clk_osc | clk_npu | DVFS divide select and throttle level from the power manager to `clk_gen` | handshake | BLK-ctrl |
| clk_npu | clk_osc | Divider-switch done and PLL lock to the power manager | 2-flop | BLK-ctrl |

## 4. DVFS and thermal throttling

The frozen DVFS table has three points: nominal 1.0 GHz, a 0.5 GHz decode point and a throttle stepped down from 1.0 GHz until the junction is at or below 105 °C [S3]. `clk_gen` in BLK-ctrl implements all three on one PLL:

- **Decode point.** A divide-by-2 flop and a glitch-free two-input clock switch (each leg's enable passes two flip-flops on the falling edge of its own clock, and the switch changes only while both legs are low) select 1000 or 500 MHz without a runt pulse [S2] [A5]. Firmware writes `CLK_CTRL.DECODE_DIV` before a decode chain and clears it before prefill (`EDGELLMM2-AP-REGISTER-MAP`); the switch takes about four cycles of the slower clock, and `CLK_STATUS.SWITCH_BUSY` reports it.
- **Throttle.** A 16-slot pulse-swallowing gate removes k of every 16 edges of `clk_npu` (k = 0 to 12, so the average clock steps by 62.5 MHz down to 250 MHz) [A5]. `pwr_mgr` compares the `tsense` code with `THERM_LIMIT` every 1 ms and raises k by one while the junction is above the limit, and lowers it once the junction is 3 °C below (`THERM_STEP`); `CLK_CTRL.THROTTLE_AUTO` enables the loop and `THROTTLE_MAN` sets a floor. Every remaining edge keeps the 1.0 GHz timing, so throttling adds no timing corner.
- **Crossings.** The divide select and the throttle level cross from `clk_osc` to `clk_npu` through the handshake rows above; every crossing from `clk_npu` to another clock uses an asynchronous FIFO or a handshake, which tolerate the frequency change.
- **Verification.** VP-048 checks the switch for glitches and the throttle loop in simulation; VP-022 checks the junction limit on silicon.

## 5. Rules

- Two-flop synchronizers carry single-bit levels only; multi-bit values cross through an asynchronous FIFO with gray-coded pointers or a handshake that holds the data stable until acknowledged [S2].
- Every reset asserts asynchronously and releases synchronously to the clock it resets, except the pilot's, which is synchronous as the shuttle defines it [S1] [S2].
- No signal crosses between clocks outside the rows above; the S6 review and the formal properties of `EDGELLMM2-AP-VERIFICATION-PLAN` check that.
- The pilot runs on one clock with one synchronous reset, so it has no crossing [S1].
- Clock gating of `clk_npu` in D0-idle uses integrated clock-gating cells and creates no new timing domain.

## Sources

- [S1] Project files `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen: LPDDR4X at 4266 MT/s, JTAG at 10 MHz, pilot `clk` at 20 MHz or more with a synchronous reset) and `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen: REQ-CLK-001 1.0 GHz, REQ-CLK-002 20 MHz).
- [S2] C. E. Cummings, "Clock domain crossing (CDC) design and verification techniques using SystemVerilog", SNUG Boston 2008, http://www.sunburst-design.com/papers/CummingsSNUG2008Boston_CDC.pdf.
- [S3] Project file `docs/product-research/requirements/power-states.md` (EDGELLMM2-PR-POWER-STATES, frozen): DVFS points nominal 1.0 GHz, decode 0.5 GHz, throttle stepped down from 1.0 GHz to hold the junction at or below 105 °C (REQ-REL-002).

## Assumptions

- [A1] PCIe Gen3 PIPE at 32 bits per lane and 250 MHz, a common PHY configuration; the IP vendor fixes the final width and rate.
- [A2] The M.2 Key M connector carries the standard 100 MHz PCIe reference clock.
- [A3] 4266 MT/s ÷ 2 = 2133 MHz DRAM clock; a 1:4 DFI ratio gives 533.25 MHz.
- [A4] An always-on RC or ring oscillator of about 25 MHz in PD_AON; it keeps the power manager and thermal monitor running in D3hot-standby, when REFCLK may stop.
- [A5] Glitch-free switch and pulse-swallowing throttle are the RTL designer's choices; 16 slots, 12 steps and a 3 °C hysteresis are design parameters confirmed in S6.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First clock, reset and crossing plan: seven clocks, eight resets, thirteen crossings |
| 0.2 | 2026-12-17 | rtl-designer | DVFS and throttle clocking of the frozen DVFS table (glitch-free divide-by-2 switch, 16-slot throttle, thermal loop); crossings for the JTAG read path and the clock controls; PD_DDR reset sequencing; the multi-port DDR controller |
