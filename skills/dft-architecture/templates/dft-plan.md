# DFT plan: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-DFT-PLAN | 0.1 | Draft | 2026-12-16 | dft-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout Sky130 shuttle
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `docs/architecture-and-plan/micro-architecture/clock-reset.md`, `docs/product-research/requirements/srs.md` (frozen at G2)

> Template from the `dft-architecture` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. A shuttle or commercial pilot needs a scan row and a JTAG row; when the pilot cannot carry one (a tile without spare pins for a TAP), keep the row for the production die with an Approach that starts with `Deferred` or `Not in pilot` and Target `n/a`, and say how the pilot is accessed instead. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Test access

EXAMPLE: The pilot shares four bidirectional pins between the SPI host link and the JTAG test access port, selected by a test-mode input [A1]; S8 inserts the scan chains and generates the patterns.

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| EXAMPLE: Scan insertion | Full scan with mux-D flops, one chain per clock domain | 100% of flops on a chain [A2] | all | REQ-DBG-002 |
| EXAMPLE: ATPG stuck-at | Patterns from the open DFT flow, simulated on the netlist | >= 99% stuck-at coverage [A3] | all | — |
| EXAMPLE: ATPG transition | Launch-on-capture at the core clock | >= 90% transition coverage [A3] | BLK-mac-array, BLK-nonlinear, BLK-ctrl | — |
| EXAMPLE: JTAG TAP | IEEE 1149.1 TAP with IDCODE and BYPASS; scan chains as user data registers | pass: IDCODE read at bring-up | BLK-ctrl | REQ-DBG-001 |
| EXAMPLE: Latch memory test | March test driven by the controller through the register map | 100% of 64 addresses [A4] | BLK-sram | REQ-MEM-003 |

## Sources

- [S1] IEEE 1149.1 test access port and boundary-scan architecture, https://standards.ieee.org/ieee/1149.1/4484/

## Assumptions

- [A1] EXAMPLE: Pin sharing chosen because the shuttle gives a fixed number of user pins; the TAP follows [S1].
- [A2] EXAMPLE: Every flop is scannable; latches of the memory are tested by the march test instead.
- [A3] EXAMPLE: Coverage bars from the plugin plan's S8 exit check (typ.).
- [A4] EXAMPLE: Word count of the latch memory in the micro-architecture.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | EXAMPLE: First DFT plan for the pilot |
