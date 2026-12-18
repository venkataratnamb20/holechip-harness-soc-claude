# Clocks, resets and clock-domain crossings: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-CLOCK-RESET | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (sub-block clocks and port clocks), `docs/product-research/requirements/interfaces.md`

> Template from the `clock-reset-cdc` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. Every crossing between two clocks inside a block gets a CDC row with its synchronizer. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| EXAMPLE: clk_core | Shuttle clock pin from the demo board [A1] | 50 | BLK-host-if, BLK-ctrl, BLK-mac-array, BLK-nonlinear, BLK-sram | REQ-CLK-001 |
| EXAMPLE: clk_spi | Host SPI clock on an input pin [A2] | 10 | BLK-host-if | REQ-IF-002 |

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| EXAMPLE: rst_n | async-assert-sync-deassert | Shuttle reset pin, released by a reset synchronizer | clk_core | BLK-host-if, BLK-ctrl, BLK-mac-array, BLK-nonlinear, BLK-sram |
| EXAMPLE: rst_spi_n | async-assert-sync-deassert | rst_n, released by a second reset synchronizer | clk_spi | BLK-host-if |

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| EXAMPLE: clk_spi | clk_core | Command bytes | async-fifo | BLK-host-if |
| EXAMPLE: clk_spi | clk_core | Chip-select edge (frame start) | pulse | BLK-host-if |
| EXAMPLE: clk_core | clk_spi | Response byte and its valid flag | handshake | BLK-host-if |

## 4. Rules

- EXAMPLE: Two-flop synchronizers carry single-bit levels only; multi-bit values cross through the asynchronous FIFO (gray-coded pointers) or a handshake that holds the data stable [S1].
- Every reset asserts asynchronously and releases synchronously to the clock it resets [S1].
- Every block has a reset row for each clock its sub-blocks run on, and a power domain that switches off has reset rows of its own: its reset is held while it is off without resetting what stays on.
- EXAMPLE: A path that carries data back (the response byte above) has its own row; an asynchronous logic input has a row from `async` that names the pin; the Signal cell gives the port name or the bit range that crosses.
- No signal crosses between clocks outside the rows above; the S6 review and the formal properties check that.

## Sources

- [S1] C. E. Cummings, "Clock Domain Crossing (CDC) Design & Verification Techniques Using SystemVerilog", SNUG Boston 2008, http://www.sunburst-design.com/papers/CummingsSNUG2008Boston_CDC.pdf

## Assumptions

- [A1] EXAMPLE: Core clock of the selected design point; the shuttle board's clock generator reaches it.
- [A2] EXAMPLE: SPI clock the host driver uses; at most a fifth of the core clock so the FIFO keeps up.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | EXAMPLE: First clock and reset plan |
