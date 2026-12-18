# Tile integration: NX-1 pilot tile

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-DE-TILE-INTEGRATION | 0.1 | Draft | 2026-12-17 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, Tiny Tapeout pilot tile
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (Port table, frozen at G4), `pilot/tt/info.yaml`, `eda/config.toml`

> Template from the `tiny-tapeout-tile` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. Each pin of `pilot/tt/info.yaml` that is not blank has a Pin row with the same meaning; `npu-eda tt pinout` prints the rows the pinout implies, with each Port taken from the Port table (`?` where it finds none: replace it with a Port-table port, never with a made-up name), and `npu-eda tt check` records the agreement. The rows of `clk`, `rst_n` and `ena` are the shuttle's own pins and need no Port-table row. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Tile

- EXAMPLE: Shuttle Tiny Tapeout sky130 (`TinyTapeout/tt-gds-action@ttsky27a`, pdk `sky130A`) [S1]; 1x1 tile of 161.00 × 111.52 µm [S2]; top module `tt_um_acme_nx1`.
- EXAMPLE: Clock `clk` at 50 MHz from the board's clock generator [A1]; reset `rst_n`, active low, synchronised in `BLK-ctrl`.
- EXAMPLE: Quick synthesis fills 41 % of the tile with the per-PDK estimate, under the 60 % G5 allows [A2]; the `synth` run is cited in `docs/design/rtl-design.md`, section 5.

## 2. Pins

| Pin | Port | Block | Direction | Description |
| --- | --- | --- | --- | --- |
| ui_in[0] | spi_sclk | BLK-host-if | in | EXAMPLE: SPI SCLK from the host |
| ui_in[1] | spi_mosi | BLK-host-if | in | EXAMPLE: SPI MOSI from the host |
| ui_in[2] | spi_cs_n | BLK-host-if | in | EXAMPLE: SPI chip select, active low |
| uo_out[0] | spi_miso | BLK-host-if | out | EXAMPLE: SPI MISO to the host |
| uo_out[1] | irq | BLK-ctrl | out | EXAMPLE: Interrupt to the host, active high |
| uio[0] | dbg_data | BLK-ctrl | inout | EXAMPLE: Debug data, output when uio_oe[0] is 1 |
| clk | clk | BLK-ctrl | in | EXAMPLE: Tile clock |
| rst_n | rst_n | BLK-ctrl | in | EXAMPLE: Reset, active low |

## 3. Tiny Tapeout checks

- EXAMPLE: `npu-eda tt check` passes: info.yaml, docs/info.md, the eight top-module ports and this Pin table [S3]. Do not write its run ID in this file: this document is an input of the `ttcheck` run, so any edit after the run makes the run stale (`npu-eda check`, G5 `tile_valid`). Run `npu-eda tt check` once this file is final and cite the run ID in `docs/design/rtl-design.md`, section 5.
- EXAMPLE: The GDS action, precheck and gate-level test run in `.github/workflows/tt-gds.yaml`; record their results with `npu-eda import` when they pass.

## 4. Sign-off

The RTL designer signs the tile (G5 `tile_valid` needs the row).

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | tile | 2026-12-17 | EXAMPLE: Pinout, Pin table and top-module ports agree; tt check passes |

## Sources

- [S1] Tiny Tapeout, ttsky-verilog-template (commit 9b7c4c5, 2026-12-04), `.github/workflows/gds.yaml`, https://github.com/TinyTapeout/ttsky-verilog-template
- [S2] Tiny Tapeout, tt-support-tools (commit a329b99), `tech/sky130A/tile_sizes.yaml`, https://github.com/TinyTapeout/tt-support-tools
- [S3] Tiny Tapeout, tt-support-tools `project_info.py` and `project_checks.py` (precheck rules), https://github.com/TinyTapeout/tt-support-tools

## Assumptions

- [A1] EXAMPLE: The demo board's programmable clock reaches 50 MHz on `clk`; the template's `src/config.json` keeps `CLOCK_PERIOD` 20 ns to match.
- [A2] EXAMPLE: Fill and limit as the quick synthesis reports them; the run and its ID are in `docs/design/rtl-design.md`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | rtl-designer | EXAMPLE: First pinout of the pilot tile |
