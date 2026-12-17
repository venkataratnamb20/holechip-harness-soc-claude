# CN-4K clocks, resets and clock-domain crossings

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-CLOCK-RESET | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** CLIENTNPUIP-AP-ARCHITECTURE-SPEC (DP-01, Block table), CLIENTNPUIP-PR-INTERFACES, CLIENTNPUIP-PR-SRS (REQ-CLK-001 to REQ-CLK-003), CLIENTNPUIP-AP-MICROARCH-SPEC (sub-block clocks and ports).

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_core | Licensee PLL, gated per block by BLK-pmu | 1250 | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-ctrl, BLK-debug | REQ-CLK-001, REQ-CLK-003 |
| clk_fabric | Licensee SoC fabric clock of the AXI4, AXI4-Lite and APB4 ports | 1000 | BLK-ret-sram, BLK-dma, BLK-ctrl, BLK-pmu, BLK-debug | REQ-IF-001, REQ-IF-002 |
| clk_aon | Licensee always-on reference clock | 38.4 | BLK-pmu | REQ-IF-004, REQ-PWR-005 |
| clk_pilot | Tiny Tapeout clock pin, driven by the dev kit | 50 | BLK-pilot-io, BLK-mac-array, BLK-nonlinear | REQ-CLK-002 |
| clk_spi | SPI SCK pin from the dev kit's microcontroller | 12.5 | BLK-pilot-io | REQ-IF-006 |

- **Production clocks.**
  - clk_core runs at DP-01's 1.25 GHz, exactly the REQ-CLK-001 and SPEC-070 clock [S1] (ADR-0006).
  - clk_fabric at 1.0 GHz is the fabric clock of the two 256-bit AXI4 managers (64 GB/s) [S2]. It also clocks the retained bank and BLK-pmu's always-on AXI4-Lite front end, so the control core's fetch path and the host's register path need no crossing.
  - clk_aon at 38.4 MHz is a common SoC reference [A1].
- **Pilot clocks.** clk_pilot is the Tiny Tapeout template's 20 ns period [S3]; clk_spi is at most a quarter of it, 12.5 MHz [S2].

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| por_aon_n | por | Licensee power-on reset of the always-on supply | — | BLK-pmu |
| rst_aon_n | async-assert-sync-deassert | por_aon_n or the SoC reset, released by a synchroniser | clk_aon | BLK-pmu |
| rst_axil_n | async-assert-sync-deassert | Same source as rst_aon_n, released on the fabric clock for the always-on AXI4-Lite front end | clk_fabric | BLK-pmu |
| rst_core_n | async-assert-sync-deassert | BLK-pmu after the PD_CORE power-up sequence, released by a synchroniser | clk_core | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-ctrl, BLK-debug |
| rst_fabric_n | async-assert-sync-deassert | Same source as rst_core_n, released by a second synchroniser | clk_fabric | BLK-dma, BLK-ctrl, BLK-debug |
| rst_ret_n | async-assert-sync-deassert | BLK-pmu after the PD_RET power-up sequence (Off exit only) | clk_fabric | BLK-ret-sram |
| rst_cpu_n | async-assert-sync-deassert | BLK-pmu's cpu_rst_n: released only after the firmware copy completes with FW_AUTH set | clk_fabric | BLK-ctrl |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout rst_n pin, released by a synchroniser | clk_pilot | BLK-pilot-io, BLK-mac-array, BLK-nonlinear |
| rst_spi_n | async-assert-sync-deassert | rst_pilot_n, released on the SPI clock | clk_spi | BLK-pilot-io |

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_fabric | clk_core | Descriptors and write data from the AXI4 managers into the SRAM port | async-fifo | BLK-dma |
| clk_core | clk_fabric | SRAM read data towards the AXI4 managers | async-fifo | BLK-dma |
| clk_fabric | clk_core | Fabric-side busy flag into the idle output | 2-flop | BLK-dma |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-dma |
| clk_fabric | clk_core | Descriptor queues to BLK-mac-array and BLK-nonlinear | async-fifo | BLK-ctrl |
| clk_core | clk_fabric | Descriptor-complete pulses per context | pulse | BLK-ctrl |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-ctrl |
| clk_core | clk_fabric | Counter snapshot for the APB4 read | handshake | BLK-debug |
| clk_fabric | clk_core | Snapshot request from the SNAP register | pulse | BLK-debug |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-debug |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-mac-array |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-nonlinear |
| clk_aon | clk_core | Clock-gate enable (cg_en) | 2-flop | BLK-sram |
| clk_core | clk_aon | Per-block idle flags (idle_in) for D0-idle entry | 2-flop | BLK-pmu |
| clk_fabric | clk_aon | Doorbell writes and power-register writes seen by the wake latch and the sequencer | pulse | BLK-pmu |
| clk_aon | clk_fabric | PD_CORE-on status for the front end's error response, doorbell forwarding and control-core release | 2-flop | BLK-pmu |
| clk_spi | clk_pilot | Received command and data bytes | handshake | BLK-pilot-io |
| clk_spi | clk_pilot | Chip-select edge (frame start) | pulse | BLK-pilot-io |
| clk_pilot | clk_spi | Read-back byte and its valid flag | handshake | BLK-pilot-io |

## 4. Rules

- Every crossing above uses its named synchroniser; multi-bit buses cross only through an asynchronous FIFO or a handshake, never through 2-flop synchronisers [S4]. The six idle flags are independent single bits, each with its own 2-flop synchroniser.
- Every port connects to a peer on the same clock (CLIENTNPUIP-AP-MICROARCH-SPEC), so the crossings sit inside the blocks. BLK-pmu's idle_in is the one port on a clock its sub-blocks do not use; it has its clk_core to clk_aon row above.
- **Asynchronous inputs** (ports clocked `async`) each enter through a two-flop synchroniser on the receiving clock:
  - the SoC power-state request, on clk_aon;
  - the cluster event inputs, on clk_fabric;
  - the clock-gate enables, on clk_core in each receiving block (rows above);
  - the Tiny Tapeout clock and reset pins, on clk_pilot [S4].

  The core-number strap is static after reset and needs none.
- Isolation, power-switch and retention controls from BLK-pmu are quasi-static levels that change only while the target domain's clock is stopped, so their ports are `async` and need no synchroniser.
- Clock gating uses integrated clock-gating cells per block, driven by the synchronised enables (REQ-CLK-003). Reset release follows the power-up sequence in CLIENTNPUIP-AP-POWER-INTENT.

## Sources

- [S1] Project files `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS) and `target-spec-sheet.md` (CLIENTNPUIP-PR-TARGET-SPEC-SHEET): REQ-CLK-001 and SPEC-070 1.25 GHz, REQ-CLK-002 50 MHz, REQ-CLK-003 clock gating.
- [S2] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): 1.0 GHz fabric clock of the AXI4 and AXI4-Lite ports; SPI up to 12.5 MHz; pilot clock 50 MHz.
- [S3] Tiny Tapeout, `ttsky-verilog-template` `src/config.json` (CLOCK_PERIOD 20 ns), https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json, as cited by CLIENTNPUIP-PR-SRS.
- [S4] C. E. Cummings, "Clock domain crossing (CDC) design and verification techniques using SystemVerilog", SNUG Boston 2008, http://www.sunburst-design.com/papers/CummingsSNUG2008Boston_CDC.pdf.

## Assumptions

- [A1] 38.4 MHz always-on reference clock, a common client SoC crystal frequency; a licensee with another reference keeps the same synchronisers.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First clock and reset plan: five clocks, six resets, eleven crossings |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: clk_core at the specified 1.25 GHz (ADR-0006); clk_fabric also clocks BLK-ret-sram and BLK-pmu's always-on AXI4-Lite front end; resets for the front end, the retained bank and the control core's release after the authenticated firmware copy; CDC rows for every clock-gate enable, the idle flags, the DMA busy flag, the snapshot request and the front end's PD_CORE-on status |
