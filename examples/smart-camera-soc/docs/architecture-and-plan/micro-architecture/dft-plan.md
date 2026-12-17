# DFT plan: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-DFT-PLAN | 0.2 | Draft | 2026-12-17 | dft-engineer |

**Inputs:** SMARTCAMERASOC-AP-MICROARCH-SPEC, SMARTCAMERASOC-AP-CLOCK-RESET, SMARTCAMERASOC-PR-INTERFACES (pilot pin map), SMARTCAMERASOC-AP-BLOCK-BUDGET

## 1. Test access

- **Pilot slice (TTIHP27a).** The tile has 8 inputs, 8 outputs and 8 bidirectional pins, all already assigned or reserved by the frozen pilot pin map [S1], so the pilot has no JTAG port. Test access reuses the SPI port: holding `Start` (ui_in[3]) high while `rst_n` is released enters scan mode (the scan-entry latch of `BLK-pilot-io`, ADR-0008), in which SPI MOSI and MISO become scan-in and scan-out and SCK the scan clock; the debug-select pins choose the chain. No extra pins are needed.
- **Production die.** An IEEE 1149.1 TAP in `BLK-dbg` (IDCODE, BYPASS, boundary scan) with user data registers for the scan controller and an IEEE 1687 network to the embedded instruments (MBIST controllers, PLL and DDR PHY test modes) [S2]. The TAP is locked after provisioning (REQ-SEC-006) and unlocked with the authenticated token; manufacturing test runs before provisioning.

## 2. DFT items

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Pilot scan chain | Full scan with mux-D flops of the slice's sequential logic, one chain per clock (clk_pilot, clk_spi), shifted through the SPI pins in scan mode | stuck-at coverage >= 95 % [A1] | BLK-npu-array, BLK-npu-ppu, BLK-npu-ctrl, BLK-pilot-io | REQ-DBG-501 |
| Pilot ATPG | Fault for stuck-at patterns on the scan netlist of the open flow | >= 95 % stuck-at, <= 200 patterns over SPI at 10 MHz [A1] | BLK-npu-array, BLK-npu-ppu, BLK-npu-ctrl, BLK-pilot-io | — |
| Pilot SRAM test | March C- through the SPI write and read commands, no MBIST hardware | pass: march C- over all 1024 words [S1] | BLK-npu-buffer | REQ-MEM-501 |
| Pilot JTAG | No TAP on the tile (no free pins); test access by the SPI scan mode above | pass: scan mode entered and every chain shifted at 10 MHz [S1] | BLK-pilot-io | REQ-IF-501 |
| Production JTAG TAP | IEEE 1149.1 TAP with IDCODE, BYPASS, EXTEST and SAMPLE, boundary scan on every general-purpose signal pin, locked after provisioning; the DDR3L and D-PHY pins are tested by loopback instead | pass: 100 % of the general-purpose signal pins in the boundary-scan register [S2] | BLK-dbg | REQ-DBG-001, REQ-SEC-006 |
| Production scan | Full scan with compression, at least one chain per clock domain of the clock-reset table, scan clocks and enable from the TAP | stuck-at >= 98 %, transition >= 90 % [A2] | all | — |
| Production MBIST | One MBIST controller per SRAM group (NPU buffer, vector local memory, ISP, encoder, CPU caches, always-on SRAM), march C- with repair analysis on the NPU buffer | 100 % of SRAM macros tested; >= 1 spare row per NPU bank [A3] | BLK-npu-buffer, BLK-npu-vector, BLK-isp, BLK-venc, BLK-cpu, BLK-aon | REQ-MEM-004 |
| Production analog and PHY test | PLL lock and jitter test modes, DDR3L loopback through the IO ring and D-PHY loopback through IEEE 1687, ZQ calibration check | pass: every PLL locks; DDR3L and D-PHY loopback at full rate; ZQ code within its range | BLK-clkrst, BLK-ddr, BLK-ddr-io, BLK-csi-rx | REQ-CLK-003, REQ-IF-001, REQ-MEM-002 |
| Production IDDQ and power-domain test | Quiescent current per power domain with the switches off and on; IO retention of CKE and RESET_n checked with PD_SOC off | pass: leakage per domain within 2x of the characterised mean [A2]; both retained pins hold their level | all | REQ-PWR-004, REQ-PWR-003 |

## 3. Cost for the block budget

- **Pilot.** 0 extra pins; scan flops add about 10 % to the flop area of the three logic blocks, about 4,500 µm² of the 25,654 µm² headroom of the pilot area tree (SMARTCAMERASOC-AP-BLOCK-BUDGET) [A4].
- **Production.** 5 JTAG pins (TCK, TMS, TDI, TDO, TRST_n) already in the interface list [S2]. About 258 kGE of DFT logic, now inside the leaves of SMARTCAMERASOC-AP-BLOCK-BUDGET: scan muxes about 3 % of the 5,580 kGE of functional logic (167 kGE) on every block, an MBIST controller of about 8 kGE in each of the six blocks with SRAM (48 kGE), and scan compression, the IEEE 1687 network and the test controller in BLK-dbg (42 kGE) [A4]. The logic tree closes at 5,838 of 5,850 kGE with them; the thin headroom is RISK-022.
- **Unscannable logic.** The SRAM macros (MBIST), the PLLs and the D-PHY and DDR3L PHY analog parts (test modes), and the RTC on the 32.768 kHz crystal [S2] (functional test).

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): pilot pin map (8 inputs, 8 outputs, 8 bidirectional, all assigned or kept as inputs), SPI up to 10 MHz, one 1024 x 16 SRAM macro.
- [S2] Project files `docs/product-research/requirements/srs.md` (REQ-DBG-001 IEEE 1149.1, REQ-SEC-006 debug lock) and `interfaces.md` (JTAG: 4 signals plus reset, up to 10 MHz TCK).

## Assumptions

- [A1] Pilot targets set by the dft-engineer for a small datapath without memories in the chain: 95 % stuck-at; 200 patterns of about 1,000 scan flops take about 20 ms at 10 MHz.
- [A2] Production targets from common consumer-SoC practice: 98 % stuck-at and 90 % transition coverage; IDDQ screening limit at twice the characterised mean.
- [A3] One spare row per NPU buffer bank for repair, to be confirmed with the 22 nm SRAM compiler.
- [A4] Scan adds about 10 % to flop area on the pilot; on the production die scan muxes add about 3 % of logic (flops about 20 % of the gates, a scan mux about 15 % of a flop), an MBIST controller about 8 kGE, and compression, the IEEE 1687 network and the test controller about 42 kGE; Low confidence until S6 synthesis.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot scan over SPI, production JTAG, scan, MBIST and PHY test; pin and area cost |
| 0.2 | 2026-12-17 | dft-engineer | Review round 2: scan entry and SPI chain on BLK-pilot-io; DDR3L IO ring (BLK-ddr-io) in the PHY test and IO-retention check; boundary scan limited to general-purpose pins; production DFT logic itemised and carried inside the block budget (5,838 of 5,850 kGE) |
