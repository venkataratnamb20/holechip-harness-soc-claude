# CDC review: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-DE-CDC-REVIEW | 0.1 | Draft | 2026-12-17 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout sky130 shuttle
**Inputs:** `docs/architecture-and-plan/micro-architecture/clock-reset.md` (frozen at G4), `docs/design/rtl-design.md` (Module table), `constraints/sdc/pilot.sdc`

> Template from the `cdc-implementation` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. Copy From clock, To clock, Signal and Synchronizer from the S5 CDC table unchanged; the Instance names a module of the Module table or `<module>.<instance>`. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Method

EXAMPLE: Each crossing was reviewed by reading the RTL against its S5 row: synchronizer structure, source driven from a flop, no other signal between the two clocks, FIFO depth against the command rate [S1]. Lint run RUN-0123456789 is clean; the FIFO ordering property of VP-004 is proven by the formal engineer.

## 2. Crossings

| From clock | To clock | Signal | Synchronizer | Instance | Status |
| --- | --- | --- | --- | --- | --- |
| EXAMPLE: clk_spi | clk_core | Command bytes | async-fifo | nx1_host_if.u_cmd_fifo | Reviewed |
| EXAMPLE: clk_spi | clk_core | Chip-select edge (frame start) | pulse | nx1_host_if.u_cs_pulse | Reviewed |
| EXAMPLE: clk_core | clk_spi | Response byte and its valid flag | handshake | nx1_host_if.u_rsp_hs | Reviewed |

## 3. Resets

EXAMPLE: `rst_n` releases `clk_core` through `nx1_ctrl.u_rst_core` and `clk_spi` through `nx1_host_if.u_rst_spi`, chained after the core reset; both synchronizers have two stages [A1] and take the test-mode bypass.

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| EXAMPLE: rtl-designer | cdc | 2026-12-17 | Three crossings and two reset synchronizers reviewed |

## Sources

- [S1] EXAMPLE: C. E. Cummings, "Clock Domain Crossing (CDC) Design & Verification Techniques Using SystemVerilog", SNUG 2008, http://www.sunburst-design.com/papers/

## Assumptions

- [A1] EXAMPLE: Two synchronizer stages suffice at the pilot's clock frequencies.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | rtl-designer | EXAMPLE: Review of the pilot's three crossings |
