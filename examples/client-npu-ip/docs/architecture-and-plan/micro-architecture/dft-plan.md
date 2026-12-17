# CN-4K DFT plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-DFT-PLAN | 0.2 | Draft | 2026-12-17 | dft-engineer |

**Inputs:** CLIENTNPUIP-AP-MICROARCH-SPEC (sub-blocks, clocks), CLIENTNPUIP-AP-BLOCK-BUDGET (pilot area headroom), CLIENTNPUIP-PR-INTERFACES (pilot pins), state pilot `open-shuttle` on TTSKY27a.

## 1. Test access

- Pilot (open shuttle): the 4x2 tile has no spare pins beyond the 24 Tiny Tapeout pins (REQ-IF-005) and 12,194.8 µm² of area headroom (CLIENTNPUIP-AP-BLOCK-BUDGET) [S1]. Test access therefore shares pins: scan runs through the SPI pins in a test mode set by a dedicated SPI command, and the JTAG TAP of the production core is not built in the pilot; the pilot's JTAG row is the shuttle's own chip-level access, recorded so G4 sees the decision.
- Production: full scan with compression and an IEEE 1149.1 TAP are delivered as licensee-integrable DFT (the licensee's SoC owns the chip-level TAP and test pins); memory BIST covers the SRAM banks.
- Pin and area cost for the block budget: no extra pilot pins; scan muxing costs at most about 5% of the 0.07438 mm² of pilot cells [A1], about 3,700 µm² against the 12,194.8 µm² of headroom after the shared multiplier of ADR-0007, so the scan chain fits and leaves about 8,500 µm² of the margin that RISK-008 tracks.

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Pilot scan chain | One mux-D scan chain through the pilot flops, shifted over spi_mosi and spi_miso in a test mode entered by an SPI command | 100% of pilot flops on the chain [A2] | BLK-mac-array, BLK-nonlinear, BLK-pilot-io | REQ-DBG-002 |
| Pilot JTAG | No TAP in the pilot tile: the shuttle's chip-level access and the SPI read-back of every register and accumulator replace it | pass: every pilot register and accumulator read back over SPI at bring-up | BLK-pilot-io | REQ-DBG-002 |
| Pilot ATPG stuck-at | Patterns from the open DFT flow, simulated on the pilot netlist | >= 95% stuck-at coverage [A3] | BLK-mac-array, BLK-nonlinear, BLK-pilot-io | — |
| Pilot functional test | The WL-13 golden vectors streamed at 50 MHz as the production test | 100% of WL-13 vectors bit-exact | BLK-mac-array, BLK-nonlinear | REQ-PERF-012, REQ-SW-007 |
| Production scan with compression | Full scan, one chain group per clock domain, on-chip compression | 100% of flops on a chain outside the clock-gating cells [A2] | all | REQ-PROC-003 |
| Production JTAG TAP | IEEE 1149.1 TAP with IDCODE and BYPASS; scan, BIST and the APB4 debug port reachable as user data registers | pass: IDCODE and APB4 read through the TAP in simulation | BLK-debug, BLK-ctrl | REQ-DBG-001 |
| Production ATPG | Stuck-at and launch-on-capture transition patterns at clk_core | >= 99% stuck-at and >= 90% transition coverage [A3] | all | — |
| SRAM memory BIST | March C- on every bank of BLK-sram, on the retained bank of BLK-ret-sram in and out of retention mode, and on the accumulator SRAM of BLK-mac-array | 100% of bank addresses and the retention mode tested | BLK-sram, BLK-ret-sram, BLK-mac-array | REQ-MEM-001, REQ-PWR-004 |
| Power-domain test | Scan shifting with PD_CORE and PD_RET switched on; the clamp-0 and clamp-1 isolation cells checked by scan capture across each boundary | 100% of isolation cells observed [A2] | BLK-pmu, BLK-ret-sram | REQ-PWR-005 |

## Sources

- [S1] Project files `docs/product-research/requirements/interfaces.md` and `srs.md` (CLIENTNPUIP-PR-INTERFACES, CLIENTNPUIP-PR-SRS): 24 pilot pins, REQ-IF-005, REQ-DBG-002.

## Assumptions

- [A1] A mux-D scan flop costs about a quarter more area than a plain flop, and flops are about a fifth of the pilot's cells, so scan adds about 5% of cell area: 0.05 × 0.07438 mm² ≈ 0.0037 mm², an upper estimate; 12,194.8 − 3,719 ≈ 8,476 µm² of headroom remain.
- [A2] Chain coverage targets of 100% exclude the clock-gating and synchroniser flops, which are tested functionally.
- [A3] Coverage targets: 95% stuck-at for the open-flow pilot, 99% stuck-at and 90% transition for production IP, as licensee DFT reviews expect.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot scan over SPI, JTAG decision, ATPG, memory BIST and power-domain test |
| 0.2 | 2026-12-17 | dft-engineer | BLK-ret-sram and the accumulator SRAM in memory BIST; PD_RET and the clamp-1 cells in the power-domain test; pilot scan cost against the larger headroom after ADR-0007 |
