# ADR-0008: Safety mechanisms of the ASIL B path, the always-on peripheral bus and the island's own memory

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect with the rtl-designer (proposed in S4 and S5; the user accepts at G3 and G4)
- Stage: S4
- Related: REQ-SAF-001, REQ-SAF-002, REQ-SAF-003, REQ-SAF-004, REQ-SAF-008, REQ-SAF-009, REQ-PWR-004, REQ-IF-006, REQ-MEM-002, ADR-0005, ADR-0006

## Context

REQ-SAF-003 puts the camera input, the image pipeline, the CNN engine, the DRAM path, the application CPUs and the network output at ASIL B, and REQ-SAF-004 asks for a single-point fault metric of at least 90% [S1]. The first architecture protected only the CNN engine (lockstep) and the memories (ECC). In D-Standby the safety island, which must keep servicing the PMIC watchdog and listen for a CAN wake, reached the PMIC SPI, the CAN controllers and the power controller only through the crossbar of the switchable main domain, and its 96 KiB of memory sat in the switchable shared SRAM [S1] [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Mechanisms per ASIL B block (CSI-2 CRC and counters; image-pipeline known pattern and signature each frame; end-to-end ECC, parity, timeouts and firewalls on the crossbar; cache ECC and redundant post-processing on both A55-class cores compared by the island; list CRC and counter) | Covers every block of REQ-SAF-003 with standard mechanisms; no core change | Twice the CPU time for the ASIL B post-processing; about 0.1 mm² of logic | ADASVISIONSOC-AP-ARCHITECTURE-SPEC section 4 |
| B | Lockstep application cores | Higher CPU coverage | REQ-PERF-010 fixes Cortex-A55-class cores, which have no lockstep mode | [S1] |
| C | Always-on APB segment (BLK-aon-bus) from the island to the PMIC SPI, error pin, CAN and power controller; the crossbar is its second manager while the main domain is on; the island's 96 KiB as its own TCM | The standby path never crosses a switched domain; the island's memory stays powered with it | One more block and two crossings | ADASVISIONSOC-AP-POWER-INTENT |
| D | Keep the main domain powered in D-Standby | No new block | Its leakage breaks the 100 mW standby budget's 10 mW of gated-domain leakage | [S2] |

## Decision

We choose A and C. Each ASIL B block gets the mechanism and the diagnostic-coverage target of ADASVISIONSOC-AP-ARCHITECTURE-SPEC section 4, each with a VP row; the FMEDA of S11 confirms the targets. The safety island keeps its own 96 KiB TCM and reaches the PMIC watchdog, the error pin, the CAN wake logic and the power controller through BLK-aon-bus in the always-on domain; in D-Standby its clock and the bus clock switch to the 25 MHz reference before the PLLs stop.

## Consequences

- Positive: REQ-SAF-001 to REQ-SAF-003 are carried by blocks with mechanisms; the D-Standby path is an always-on Path row of the power intent that `upf_draft.py --check` verifies.
- Negative: the ASIL B post-processing, which could have been split over the two cores, now runs whole on each, so one core must finish it inside the 5 ms leaf of the S3 latency tree [S2] (assumption of use in the safety manual); the DC targets are targets until the FMEDA.
- Follow-ups: the S11 FMEDA (VP-033), the dependent-failure analysis of the shared accumulator storage and of the always-on bus.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-SAF-003 ASIL allocation, REQ-SAF-004 SPFM 90%, REQ-SAF-008 safe state, REQ-PERF-010 two Cortex-A55-class cores, REQ-PWR-004 standby with the safety island listening for a CAN wake.
- [S2] Project files `docs/product-research/requirements/power-states.md` (ADASVISIONSOC-PR-POWER-STATES: D-Standby keeps the safety island at reduced clock, CAN wake logic and LPDDR4X self-refresh) and `ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET: standby root 100 mW, leakage of power-gated domains 10 mW, SRAM tree with 96 KiB of safety-island memory, post-processing latency leaf 5 ms).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | chief-architect | Proposed: mechanisms for every ASIL B block, the always-on peripheral bus and the island's own TCM |
