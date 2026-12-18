# CDC review: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-DE-CDC-REVIEW | 0.1 | Draft | 2026-12-18 | rtl-designer |

**Product:** SIM-1 secure wireless microcontroller, pilot tile on the Tiny Tapeout sky130 shuttle TTSKY27a
**Inputs:** `docs/architecture-and-plan/micro-architecture/clock-reset.md` (Clock, Reset and CDC tables), `docs/design/rtl-design.md` (Module table), `constraints/sdc/pilot.sdc`

## 1. Method

G5 judges the pilot tile. The CDC table of `clock-reset.md` has no row for a pilot block: "The pilot has a single clock, so it has no crossing" [S1]. The review therefore checks that the RTL has no crossing the plan missed, by reading every module of the Module table:

- Every flop of the tile is clocked by the `clk` pin, clk_pilot. The DFT-rule run RUN-5c3dc935ec counts all 816 flops on clk_pilot and finds no gated or divided clock.
- No module has a second clock port, and no signal is used as a clock.
- The pin inputs `ui_in` and `uio_in` are on clk_pilot in the Port table: the host changes them after the falling edge of the clock it shares with the tile (`pilot/tt/docs/info.md`), and the SDC gives them an input delay against clk_pilot. They are not asynchronous inputs and have no synchronizer.
- The only asynchronous input is the reset pin (Resets, below).

Lint run RUN-c2c74c641c is clean. The verification plan asks for no formal crossing property on a pilot block.

## 2. Crossings

The pilot blocks have no crossing, so the table has no row; the 28 crossings of `clock-reset.md` [S1] belong to production blocks, which have no RTL in this program (`rtl-design.md`).

| From clock | To clock | Signal | Synchronizer | Instance | Status |
| --- | --- | --- | --- | --- | --- |

## 3. Resets

rst_pilot_n (Reset table: asserted asynchronously, released synchronously, from the Tiny Tapeout `rst_n` pin, on clk_pilot) is `tt_um_secure_iot_mcu.u_rst`, an instance of `sim1_reset_sync` with two stages [A1]. Its output resets every control flop of the three blocks. With the test-mode pin `uio[7]` high the pin drives the reset directly, for scan test. The cocotb test `test_reset_release_and_test_mode` shows both: a byte offered on the first clock edge after the pin's release is not taken in normal use and is taken in test mode (RUN-699c3d5857).

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | cdc | 2026-12-18 | One clock, no crossing in the pilot tile; one reset synchronizer reviewed; signed by the role agent in the example's S6 work, to be confirmed by the product owner at G5 |

## Sources

- [S1] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (SECUREIOTMCU-AP-CLOCK-RESET): the Clock table (clk_pilot for the three pilot blocks), the Reset table (rst_pilot_n) and the CDC table of 28 crossings, none of a pilot block.

## Assumptions

- [A1] Two synchronizer stages suffice at 25 MHz: the reset is released at most once per power-up or test, with a full 40 ns period for the first stage to settle.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | rtl-designer | Review of the pilot tile: one clock, no crossing, one reset synchronizer |
