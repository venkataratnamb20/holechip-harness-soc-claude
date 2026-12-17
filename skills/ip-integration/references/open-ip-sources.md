# Where to find open IP

Start from designs with tests and releases. For each candidate, pin a commit, read the LICENSE file at that commit, and write its SPDX identifier in the IP table; licences change between versions, so the notes below are where to look, not a licence ruling.

| Source | What it offers | Licence to verify |
| --- | --- | --- |
| OpenTitan, https://github.com/lowRISC/opentitan | Silicon-proven peripherals (UART, SPI host and device, I2C, GPIO), the `prim` library (synchronizers, FIFOs, arbiters), TileLink-UL fabric, DV methodology | LICENSE at the commit (Apache-2.0 at the time of writing) |
| PULP platform, https://github.com/pulp-platform | `common_cells` (FIFOs, CDC, arbiters), `axi` (AXI4 and AXI4-Lite crossbars, converters), `apb` | LICENSE of each repository (Solderpad, `SHL-0.51`, for most) |
| verilog-axi, https://github.com/alexforencich/verilog-axi | AXI4 and AXI4-Lite interconnect, register slices, adapters, with cocotb tests | LICENSE at the commit (MIT at the time of writing) |
| PicoRV32, https://github.com/YosysHQ/picorv32 | Small RISC-V core that fits open shuttles | LICENSE at the commit (ISC at the time of writing) |
| SERV, https://github.com/olofk/serv | Bit-serial RISC-V core, among the smallest | LICENSE at the commit |
| Tiny Tapeout silicon-proven projects, https://tinytapeout.com/runs/silicon-proven | Tiles confirmed working on returned chips, with their sources: proven pin-level ideas for a tile | Each project's own LICENSE |
| ZipCPU, https://github.com/ZipCPU | Wishbone and AXI bridges with formal properties (`wb2axip`) | LICENSE of each repository |

## How to pin

1. Clone at a commit dated on or before the project's as-of date when the project is in as-of mode (`git log -1 --format=%H,%cd`).
2. Copy only the files the design uses, with LICENSE and NOTICE, into `rtl/ip/<name>/` or the tile's `src/`.
3. Record the commit hash in the IP table's Version and the repository URL in Source; add the repository to the source pack (`npu-source add`) when a document cites it.
4. Read the licence and write the SPDX identifier from https://spdx.org/licenses/; a file with no licence is not open source: do not use it.
