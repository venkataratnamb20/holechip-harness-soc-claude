# ADR-0006: System bus, secure mailbox and debug access

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer; accepted by the example's product owner
- Stage: S3
- Related: REQ-SEC-003, REQ-SEC-008, REQ-DBG-001, REQ-MEM-003, REQ-IF-009, ADR-0005

## Context

SIM-1 is a microcontroller, so its "system interface" is the on-chip bus fabric, the path into the secure core and the debug port. The secure core must be unreachable from the application domain except through a defined path (REQ-SEC-003); the NPU needs a weight stream from NVM of at least 128 MB/s [S1]; and a QFN40 leaves few pins for debug (REQ-IF-009, 24 GPIOs [S1]).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | One 32-bit bus shared by all masters, isolation by address filters; 4-wire JTAG | Simplest fabric | A bus or filter fault exposes the secure SRAM; JTAG costs 4 pins | [A1] |
| B | 32-bit application bus with DMA; a separate secure bus behind a register mailbox; a dedicated NPU weight port on the NVM; 2-wire cJTAG debug gated by the secure core | Isolation by construction; weight stream does not load the main bus; 2 debug pins | A second bus and the mailbox add area and verification | REQ-SEC-003, REQ-MEM-003; ppa-budget [S1] |
| C (do nothing) | Leave the fabric to S4 | No decision now | The isolation and pin-budget requirements already constrain it | — |

## Decision

We choose B. The secure core sits on its own bus with its private SRAM, OTP and crypto engines; the only path in is a mailbox of 32-bit registers (interfaces file, "Secure mailbox"). The NPU reads weights from NVM over a dedicated 32-bit port at 32 MHz. Debug uses 2-wire cJTAG carrying RISC-V external debug, opened or closed by the secure core according to the lifecycle state.

## Consequences

- Positive: REQ-SEC-003 and REQ-SEC-008 hold by construction; the weight stream (REQ-MEM-003) is independent of radio and CPU traffic; debug costs 2 pins.
- Negative and accepted trade-offs: a second bus and the mailbox are extra verification work in S5 to S7; cJTAG needs a probe that supports IEEE 1149.7.
- Follow-ups: S4 picks the bus protocol (for example AMBA AHB or TileLink) and the open RTL for it.
- How to revisit: an S4 area or verification estimate that makes the separate secure bus unaffordable within the 0.25 mm² secure-subsystem budget [S1].

## Assumptions

- [A1] Judgement of the chief architect: address filtering on a shared bus is weaker evidence for a PSA Certified Level 2 evaluation than a separate bus.

## Sources

- [S1] Project files `docs/product-research/requirements/srs.md` (0.3), `ppa-budget.md` (0.1) and `interfaces.md` (0.2): weight bandwidth of 128 MB/s, 24 GPIOs, secure-subsystem area of 0.25 mm², secure mailbox.
