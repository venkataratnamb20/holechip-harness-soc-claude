# ADR-0008: Pilot test access through the SPI pins, no JTAG on the tile

- Status: Proposed
- Date: 2026-12-16
- Deciders: dft-engineer, chief-architect; to be accepted by the user at G4
- Stage: S5
- Related: REQ-IF-501, REQ-DBG-501, REQ-MEM-501, REQ-AREA-501, REQ-DBG-001, RISK-004

## Context

The TTIHP27a tile has 8 inputs, 8 outputs and 8 bidirectional pins, and the frozen pilot pin map assigns every input and output and keeps the bidirectional pins as inputs [S1]. A shuttle pilot still needs a test-access plan with scan and a JTAG position (the G4 DFT check asks for both). Adding a TAP would need four or five pins the pin map does not have.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Scan mode entered by holding Start high at reset; SPI MOSI, MISO and SCK become scan-in, scan-out and scan clock; debug-select pins pick the chain; no TAP | No pin change; no ECO on the frozen interfaces | Scan only through the SPI rate (10 MHz) | [S1][S2] |
| B | A JTAG TAP on uio[0:4] | Standard access | Changes the frozen pin map (ECO on SMARTCAMERASOC-PR-INTERFACES); adds a TAP to a 0.25 mm² budget | [S1] |
| C | No scan on the pilot | Smallest area | No structural test of the silicon that proves the arithmetic | [S2] |

## Decision

We choose option A because it gives the pilot a scan chain without touching the frozen pin map and costs about 4,500 µm² of the 25,654 µm² pilot area headroom [S2]; the production die keeps a full IEEE 1149.1 TAP (REQ-DBG-001).

## Consequences

- Positive: structural test of the pilot with 0 extra pins; the same SPI bench drives functional and scan tests.
- Negative and accepted trade-offs: scan shifting at 10 MHz; about 200 patterns take about 20 ms, acceptable for bring-up [S2].
- Follow-ups: the scan-mode entry latch is part of the pilot host interface `BLK-pilot-io` (sub-block `rst_scan`) in SMARTCAMERASOC-AP-MICROARCH-SPEC; VP-033 covers the SPI commands.
- How to revisit: a later shuttle with free pins, or a test-access standard required by the shuttle.

## Assumptions

- [A1] Pattern count and scan length as estimated in SMARTCAMERASOC-AP-DFT-PLAN.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): pilot pin map.
- [S2] Project files `docs/architecture-and-plan/micro-architecture/dft-plan.md` (SMARTCAMERASOC-AP-DFT-PLAN) and `block-budget.md` (SMARTCAMERASOC-AP-BLOCK-BUDGET): scan cost and pilot area headroom.
