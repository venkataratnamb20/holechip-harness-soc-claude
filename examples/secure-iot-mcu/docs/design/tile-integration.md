# Tile integration: SIM-1 pilot tile

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-DE-TILE-INTEGRATION | 0.1 | Draft | 2026-12-18 | rtl-designer |

**Product:** SIM-1 secure wireless microcontroller, Tiny Tapeout pilot tile `tt_um_secure_iot_mcu`
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (Port table), `clock-reset.md`, `dft-plan.md`, `pilot/tt/info.yaml`, `eda/config.toml`

## 1. Tile

- Shuttle TTSKY27a (ADR-0002): Tiny Tapeout sky130, `TinyTapeout/tt-gds-action@ttsky27a`, pdk `sky130A` [S1]; 2x2 tiles, the size the product owner fixed (ADR-0001); top module `tt_um_secure_iot_mcu` with the eight ports of the template.
- Clock `clk` is clk_pilot at 25 MHz [S3]; `pilot/tt/src/config.json` sets `CLOCK_PERIOD` to 40 ns to match [A1]. Reset `rst_n` is active low, asserted asynchronously and released on `clk` by `sim1_reset_sync` in the tile top (rst_pilot_n of `clock-reset.md`).
- Every block pin of the tile belongs to BLK-pilot-hostif (REQ-IF-010): `sim1_hostif` drives `uo_out`, `uio_out` and `uio_oe`; BLK-pilot-mac and BLK-pilot-aes are reached only through it.
- `uio_oe` is the constant `0x76` [A2]: `uio[1]`, `uio[2]`, `uio[4]`, `uio[5]` and `uio[6]` are outputs, `uio[0]`, `uio[3]` and `uio[7]` inputs, in every mode.
- The quick-synthesis area and the tile fit are in `rtl-design.md` (Constraints and quick synthesis), with their run.

## 2. Pins

A byte moves on a rising edge of `clk` where its valid and ready pins are both high. The host changes its pins after the falling edge.

| Pin | Port | Block | Direction | Description |
| --- | --- | --- | --- | --- |
| ui_in[0] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 0 |
| ui_in[1] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 1 |
| ui_in[2] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 2 |
| ui_in[3] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 3 |
| ui_in[4] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 4 |
| ui_in[5] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 5 |
| ui_in[6] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 6 |
| ui_in[7] | ui_in | BLK-pilot-hostif | in | Host byte in, bit 7 |
| uo_out[0] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 0 |
| uo_out[1] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 1 |
| uo_out[2] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 2 |
| uo_out[3] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 3 |
| uo_out[4] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 4 |
| uo_out[5] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 5 |
| uo_out[6] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 6 |
| uo_out[7] | uo_out | BLK-pilot-hostif | out | Tile byte out, bit 7 |
| uio[0] | uio | BLK-pilot-hostif | in | in_valid: the host offers a byte on ui (input) |
| uio[1] | uio | BLK-pilot-hostif | out | in_ready: the tile takes the byte (output) |
| uio[2] | uio | BLK-pilot-hostif | out | out_valid: the tile offers a byte on uo (output) |
| uio[3] | uio | BLK-pilot-hostif | in | out_ready: the host takes the byte (input) |
| uio[4] | uio | BLK-pilot-hostif | out | STATUS.IDLE: no command in progress (output) |
| uio[5] | uio | BLK-pilot-hostif | out | STATUS.DONE: the last command has finished (output) |
| uio[6] | uio | BLK-pilot-hostif | out | STATUS.TEST: a test read-out is in progress (output) |
| uio[7] | uio | BLK-pilot-hostif | in | test_mode: high only in scan test, the rst_n pin then resets every flop directly (input) |
| rst_n | rst_n | BLK-pilot-hostif | in | Demo-board reset, active low |

The `clk` and `ena` pins have no row: the Port table gives the pilot's clock as clk_pilot of `clock-reset.md`, not as a port, and `ena` drives no logic.

Test pins. `uio[7]` is the one pin the scan test needs beyond the three the DFT plan shares (`ui_in[0]` scan-in, `ui_in[1]` scan-enable, `uo_out[0]` scan-out once a chain is inserted): a test mode held in a flop of the chain cannot keep the reset synchronizer bypassed while the chain shifts, so the bypass is a pin (`dft-implementation.md`; finding F-05 of `quality/phase3-findings.md`). The demo board holds it low.

## 3. Tiny Tapeout checks

- `npu-eda tt check` checks `info.yaml`, `docs/info.md`, the listed sources, the eight top-module ports and this Pin table [S2]. Its run is cited in `rtl-design.md` (Constraints and quick synthesis), not here: this document is an input of the run, so naming the run here would change the document and make the run stale.
- The GDS action, the precheck and the gate-level test run from `.github/workflows/tt-gds.yaml` (written by `npu-eda tt workflows --write`) once the project is pushed; their results are recorded with `npu-eda import` when they exist. Nothing is hardened in S6.

## 4. Sign-off

The RTL designer signs the tile (G5 `tile_valid` needs the row).

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | tile | 2026-12-18 | Pinout, Pin table and top-module ports agree and `npu-eda tt check` passes; signed by the role agent in the example's S6 work, to be confirmed by the product owner at G5 |

## Sources

- [S1] Tiny Tapeout, ttsky-verilog-template (commit 9b7c4c5), `.github/workflows/gds.yaml`, https://github.com/TinyTapeout/ttsky-verilog-template, vendored into `pilot/tt/` by `npu-eda tt init` (see `pilot/tt/NOTICE`).
- [S2] Tiny Tapeout, tt-support-tools (commit a329b99), `project_info.py` and `project_checks.py` (precheck rules), https://github.com/TinyTapeout/tt-support-tools
- [S3] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (SECUREIOTMCU-AP-CLOCK-RESET): clk_pilot at 25 MHz from the demo-board clock pin; rst_pilot_n from the rst_n pin.

## Assumptions

- [A1] Clock period = 1 ÷ frequency: 1 ÷ 25 MHz = 40 ns.
- [A2] `0x76` is binary 0111 0110: bits 1, 2, 4, 5 and 6 set.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | rtl-designer | First pinout of the pilot tile: byte handshake on ui, uo and uio[3:0], STATUS on uio[6:4], test_mode on uio[7] |
