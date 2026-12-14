# Competitors: Finch open teaching SoC

Project: finch · Segment: open RISC-V microcontroller platforms for teaching and research tape-outs (MRD) · Revision: r1 · Date: 2026-12-14 (as-of mode: products and sources on or before 2024-06-30) · Owner: competitive-analyst

## Method

- One row per open SoC platform a course or research group could adopt instead of OURS at the as-of date. There is no commercial teaching SoC to buy; the alternatives are other open platforms.
- Non-ML adaptation: Peak TOPS and TOPS/W are `n/a`; Precision holds the ISA or core; Software holds the tool flow; Process holds the silicon reported.
- Confidence: `Medium` = project paper or documentation without full conditions; `Low` = not fetched in this run.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-epfl-x-heep | EPFL | X-HEEP | Configurable RISC-V microcontroller for accelerator research | TSMC 65 nm (HEEPocrates silicon) | n/a | RV32 cores CV32E20, CV32E40X or CV32E40P | 0.048 [S1] | n/a | 32 KiB banks, count configurable; 256 KiB in HEEPocrates | OBI bus; timer, GPIO, I2C, SPI, UART, DMA, interrupt controller; XAIF accelerator interface | FuseSoC with Verilator; Questa, Design Compiler, Genus, Vivado supported | [S1] | Medium |
| COMP-pulp-platform-pulpissimo | PULP Platform | PULPissimo | Microcontroller platform of the PULP chips | 22 nm FDX (Quentin) | n/a | RI5CY or Ibex (2-stage) | n/a | n/a | n/a | uDMA with SPI master, I2S, camera interface, I2C, UART, Hyperbus; JTAG debug | Questa or Xcelium for simulation; Vivado for FPGA; Verilator planned | [S2] | Medium |
| COMP-efabless-caravel | Efabless | Caravel | Open SKY130 test harness with a management SoC around a user project | SKY130 | n/a | management SoC core not stated on the page read | n/a | n/a | n/a | harness IO ring; user area about 3000 µm × 3600 µm | open SKY130 flow | [S3] | Medium |

## Gaps and conflicts

- COMP-epfl-x-heep: Power (W) is the 48 mW maximum at 470 MHz and 1.2 V on HEEPocrates [S1]; the 6 mm² layout includes 256 KiB SRAM [S1]. RTL size not stated.
- COMP-pulp-platform-pulpissimo: memory size, silicon area and RTL size not stated on the README [S2]; the README says it is more complete and complex than its predecessor [S2].
- COMP-efabless-caravel: the harness die is 3.2 mm × 5.3 mm [S3]; the management SoC details are on pages not read in this run.
- Not included: the lowRISC Ibex demo system and Tiny Tapeout (a tile shuttle, not an SoC) were not fetched [A1].

## Sources

- [S1] Machetti et al., X-HEEP, arXiv 2401.05548v1, January 2024, https://arxiv.org/html/2401.05548v1 (accessed 2026-12-14)
- [S2] PULP Platform, PULPissimo README (repository active before 2024-06-30; stored copy), https://github.com/pulp-platform/pulpissimo (accessed 2026-12-14)
- [S3] Efabless, Caravel harness documentation, © 2021, https://caravel-harness.readthedocs.io/en/latest/ (accessed 2026-12-14)

## Assumptions

- [A1] Research budget: only three platforms fetched; others left out rather than listed from memory.
