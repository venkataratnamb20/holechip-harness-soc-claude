# Micro-architecture specification: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout Sky130 shuttle
**Inputs:** `docs/architecture-and-plan/architecture/architecture-spec.md` (Block table, frozen at G3), `docs/architecture-and-plan/micro-architecture/clock-reset.md`, `docs/architecture-and-plan/micro-architecture/power-intent.md`

> Template from the `microarch-spec-writer` skill. Every row and line marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. Every `BLK-` ID comes from the frozen architecture spec; clock names come from `clock-reset.md` and power-domain names from `power-intent.md`. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Scope

EXAMPLE: This document refines the selected design point of the architecture spec into sub-blocks and frozen ports for S6 RTL. The pilot tile runs one clock of 50 MHz [A1] from the shuttle's clock pin and takes commands over SPI [S1].

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| EXAMPLE: BLK-host-if | spi_shift | SPI mode 0 shift register and bit counter | clk_spi | PD_AON | REQ-IF-002 |
| EXAMPLE: BLK-host-if | cmd_fifo | 4-entry [A2] asynchronous FIFO from the SPI clock to the core clock | clk_core | PD_AON | REQ-IF-002 |
| EXAMPLE: BLK-ctrl | seq | Layer sequencer state machine | clk_core | PD_AON | REQ-PERF-003 |
| EXAMPLE: BLK-ctrl | csr | Control and status registers of the register map | clk_core | PD_AON | REQ-DBG-002 |
| EXAMPLE: BLK-mac-array | pe_grid | 4 x 4 [A3] INT8 processing elements with INT32 accumulators | clk_core | PD_CORE | REQ-PERF-003, REQ-NUM-001 |
| EXAMPLE: BLK-nonlinear | softmax_norm | Softmax, RMSNorm and GELU units from the numerics table | clk_core | PD_CORE | REQ-NUM-001 |
| EXAMPLE: BLK-sram | latch_bank | 512-bit [S2] latch memory, 16 words of 32 bits | clk_core | PD_CORE | REQ-MEM-003 |

## 3. Ports

Ports are frozen at G4: a later change needs an ECO the user approves.

Every port names its counterpart in the Peer cell: `BLK-<block>.<port>` (several, comma-separated, for a broadcast or a concatenation), or `external` for a chip pin. G4 `microarch_valid` checks that the counterpart exists, names this port back, has a compatible direction and the same width (or the widths of several counterparts sum to it). Every command of `isa.md` is named in the Description of the port that delivers it to its block (or in a register of that block): G4 `isa_delivered`. A memory has an address or request port per client beside its data ports.

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: BLK-host-if | spi_sck | in | 1 | clock (SPI mode 0) | async | external | Host SPI clock: the source of clk_spi, so no synchroniser |
| EXAMPLE: BLK-host-if | spi_mosi | in | 1 | SPI mode 0 | clk_spi | external | Command and data from the host |
| EXAMPLE: BLK-host-if | spi_miso | out | 1 | SPI mode 0 | clk_spi | external | Response to the host |
| EXAMPLE: BLK-host-if | cmd | out | 8 | valid/ready | clk_core | BLK-ctrl.cmd | Decoded command byte |
| EXAMPLE: BLK-ctrl | cmd | in | 8 | valid/ready | clk_core | BLK-host-if.cmd | Command byte from the host interface |
| EXAMPLE: BLK-ctrl | mac_start | out | 1 | pulse | clk_core | BLK-mac-array.start | Starts one tile of the MAC array |
| EXAMPLE: BLK-ctrl | nl_cmd | out | 4 | valid/ready | clk_core | BLK-nonlinear.cmd | Unit select and start for the nonlinear block |
| EXAMPLE: BLK-ctrl | sram_addr | out | 4 | wire | clk_core | BLK-sram.addr | Word address of the latch bank |
| EXAMPLE: BLK-mac-array | start | in | 1 | pulse | clk_core | BLK-ctrl.mac_start | GEMM: tile start |
| EXAMPLE: BLK-nonlinear | cmd | in | 4 | valid/ready | clk_core | BLK-ctrl.nl_cmd | SOFTMAX, NORM, ACT and ROPE: selects the unit and starts it |
| EXAMPLE: BLK-mac-array | act_in | in | 32 | valid/ready | clk_core | BLK-sram.rdata | Four INT8 activations per cycle |
| EXAMPLE: BLK-mac-array | acc_out | out | 128 | valid/ready | clk_core | BLK-nonlinear.acc_in | Four INT32 accumulators |
| EXAMPLE: BLK-nonlinear | acc_in | in | 128 | valid/ready | clk_core | BLK-mac-array.acc_out | Four INT32 accumulators to requantise |
| EXAMPLE: BLK-nonlinear | x_in | in | 32 | valid/ready | clk_core | BLK-sram.rdata | Four INT8 inputs per cycle |
| EXAMPLE: BLK-nonlinear | y_out | out | 32 | valid/ready | clk_core | BLK-sram.wdata | Four INT8 results per cycle |
| EXAMPLE: BLK-sram | addr | in | 4 | wire | clk_core | BLK-ctrl.sram_addr | Word address |
| EXAMPLE: BLK-sram | wdata | in | 32 | wire | clk_core | BLK-nonlinear.y_out | Write data |
| EXAMPLE: BLK-sram | rdata | out | 32 | wire | clk_core | BLK-mac-array.act_in, BLK-nonlinear.x_in | Read data to both readers, one cycle after the address |

## 4. Interfaces between blocks

EXAMPLE: Every valid/ready port transfers a word when both signals are high on the same rising edge of its clock; no port may combinationally depend on its own ready. The only clock crossing is inside BLK-host-if and is listed in `clock-reset.md`.

## 5. Timing and area notes

EXAMPLE: The MAC array closes timing at the 50 MHz [A1] core clock with one pipeline stage per processing element; block areas and power are in `block-budget.md`.

## 6. Sign-off

The RTL designer and the chief architect sign off the micro-architecture and the port list (G4 `microarch_valid` needs both roles on both scopes); a later change needs an ECO and a new sign-off.

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-16 | EXAMPLE: Ports frozen after the compiler engineer reviewed the firmware-facing ones |
| chief-architect | micro-architecture, ports | 2026-12-16 | EXAMPLE: Agrees with the architecture spec and the selected design point |

## Sources

- [S1] Tiny Tapeout clock specification, https://tinytapeout.com/specs/clock/
- [S2] Tiny Tapeout memory specification (latch memory per tile), https://tinytapeout.com/specs/memory/

## Assumptions

- [A1] EXAMPLE: Core clock from the selected design point; confirmed by the S6 synthesis run.
- [A2] EXAMPLE: FIFO depth covers the longest burst the SPI protocol sends between two core-clock reads.
- [A3] EXAMPLE: Array size of the selected design point in the frozen design-space study.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | EXAMPLE: First draft from the G3 architecture |
