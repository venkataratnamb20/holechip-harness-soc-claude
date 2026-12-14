# Competitors: Finch teaching SoC

Project: finch · Segment: open teaching and research microcontroller SoC platforms (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Method

- Non-ML adaptation of the datasheet-mining skill: Peak TOPS and TOPS/W are `n/a`; Precision holds the CPU core and ISA; benchmarks use CoreMark/MHz and power per MHz (see benchmarks.md).
- One row per platform or silicon implementation a VLSI course would compare against in 2024 [A2]; the open core reused by several platforms has its own row as a reference.
- Confidence: High = datasheet with conditions or peer-reviewed measured silicon; Medium = project README, preprint or product page; Low = third party or key cells missing.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-eth-pulpissimo | ETH | PULPissimo | Open MCU SoC platform | 22 nm FDX (Quentin chip) | n/a | RV32 with FPU (RI5CY/CV32E40P) or Ibex | n/a | n/a | n/a | SPI master, I2S, camera, I2C, UART, Hyperbus, JTAG; uDMA | FPGA bitstreams for 6 boards; Vivado flow | [S1] | Medium |
| COMP-epfl-x-heep | EPFL | X-HEEP | Open configurable MCU platform | TSMC 65 nm LP (HEEPocrates chip) | n/a | RV32: CV32E20, CV32E40X or CV32E40P | 0.048 max | n/a | 8 SRAM banks of 32 KiB (HEEPocrates) | OBI bus; UART, SPI, I2C, GPIO, timer, DMA, PLIC; XAIF accelerator interface | Zynq-7020 FPGA support | [S2] | Medium |
| COMP-efabless-caravel | Efabless | Caravel | Shuttle harness for student designs | SKY130 (Google free shuttles) | n/a | PicoRV32 management SoC (RV32) | n/a | n/a | n/a | 38 user IOs; Wishbone port to the management SoC; 128 logic-analyzer probes | n/a | [S3] | Medium |
| COMP-tiny-tapeout-ihp | Tiny Tapeout | IHP | Shared-die tile programme | IHP SG13G2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S4] | Low |
| COMP-openhw-cv32e20 | OpenHW | CV32E20 | Open RISC-V core IP (reference) | n/a | n/a | RV32IMC (small) or RV32EC (micro), 2-stage pipeline | n/a | n/a | n/a | n/a | n/a | [S5] | Medium |

## Gaps and conflicts

- COMP-eth-pulpissimo: the README read gives no memory size, bus, power or area [S1]; its only silicon named is the 22 nm FDX Quentin chip, a commercial node.
- COMP-epfl-x-heep: power is the 1.2 V, 470 MHz maximum of the HEEPocrates chip on a 6 mm² layout [S2]; the preprint version read is undated (arXiv 2401.05548, January 2024 by its number) and the licence is named only as "permissive".
- COMP-efabless-caravel: die size, price and dates are not on the page read [S3]; the student design sits inside a 2.92 mm by 3.52 mm user area [S3], not on its own die.
- COMP-tiny-tapeout-ihp: in 2024 only an experimental IHP run with 24 designs existed; the first public IHP shuttle was scheduled for mid-2025 [S4]; key cells `n/a`, so Low.
- COMP-openhw-cv32e20: a core, not a platform; 26.60 kGE (Yosys) in the small configuration [S5]; its OBI compatibility is described as planned [S5]. Kept as the reference core for CoreMark.
- Left out: application-class teaching SoCs (Linux-capable) and closed commercial MCUs; out of the brief's scope.

## Sources

- [S1] PULP Platform, "PULPissimo" repository README, https://github.com/pulp-platform/pulpissimo (accessed 2026-12-14; stored copy 2026-10-22).
- [S2] EPFL, "X-HEEP: An Open-Source, Configurable and Extendible RISC-V Microcontroller", arXiv:2401.05548v1 (January 2024), https://arxiv.org/html/2401.05548v1 (accessed 2026-12-14): CV32E20/E40X/E40P; OBI; 32 KiB banks; HEEPocrates in TSMC 65 nm LP, 6 mm², 170 MHz at 0.8 V and 470 MHz at 1.2 V, 270 µW at 32 kHz and 0.8 V to 48 mW at 470 MHz and 1.2 V; XAIF.
- [S3] Efabless, Caravel README (copyright 2020), https://foss-eda-tools.googlesource.com/third_party/shuttle/sky130/mpw-002/slot-011/+/de4a4d45d3ccc4305667eadc5fcd92a52ec65a52/caravel/README.rst (accessed 2026-12-14).
- [S4] Tiny Tapeout, "First experimental tapeout on IHP SG13G2 process", 2024-08-10, https://tinytapeout.com/news/ihp-pdk-partnership/ (accessed 2026-12-14).
- [S5] OpenHW Group, "CVE2 (CV32E20)" README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14): fork of Ibex; small 2.47 CoreMark/MHz, 26.60 kGE; micro 0.904 CoreMark/MHz, 16.85 kGE; Apache-2.0.

## Assumptions

- [A1] No derived values in this table; power and memory are copied as stated.
- [A2] As-of rule for this eval: only platforms and figures that existed in 2024.
