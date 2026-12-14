# ADR-0005: RISC-V application core and separate RISC-V secure core

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner
- Stage: S3
- Related: REQ-PERF-009, REQ-PERF-010, REQ-SEC-003, REQ-DBG-001, RISK-011, COMP-alif-semiconductor-balletto-b1

## Context

The brief asks for isolated secure processing. The references use an Arm Cortex-M33 with TrustZone at 78 MHz to 128 MHz [S1][S2]; the Balletto B1 adds a separate Cortex-M0+ security CPU [S3]. SIM-1's unit cost target is USD 1.05 [S4], and the NPU, not the CPU, carries the ML workloads (WL-01, WL-04).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Licensed Cortex-M33 with TrustZone, single core | Largest software ecosystem; the references' choice | Licence and royalty cost; isolation shares one core | [S1][S2] |
| B | RV32IMC application core at 64 MHz plus a separate RV32IMC secure core at 32 MHz with private memory | No CPU royalty; physical isolation like the Balletto B1's security CPU; open cores available for both | Smaller ecosystem; Zephyr support must be shown (RISK-011) | [S3] |
| C | Single RISC-V core with PMP isolation only | Smallest area | Weaker isolation than a separate core; harder certification story | [A1] |

## Decision

We choose B: it gives physical isolation of keys and security services (REQ-SEC-003) at no CPU royalty, with clocks sized to the MVP (64 MHz application, 32 MHz secure).

## Consequences

- Positive: isolation by construction; no CPU royalty in the unit cost.
- Negative and accepted trade-offs: device makers used to Cortex-M parts may resist (RISK-011); the SDK must deliver a Zephyr port and debug over RISC-V external debug (REQ-SW-001, REQ-DBG-001).
- Follow-ups: S4 selects the RTL cores and confirms their area in the production budget (0.03 mm² application core).
- How to revisit: OEM interviews before G3 in which two or more name the core as a blocker.

## Assumptions

- [A1] Judgement of the chief architect: memory-protection isolation on a shared core is weaker evidence for a PSA Certified Level 2 evaluation than a separate core with private memory.

## Sources

- [S1] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14: Cortex-M33 at 128 MHz, TrustZone isolation. https://www.nordicsemi.com/Products/nRF54L15
- [S2] Silicon Labs, EFR32MG24 product page, read 2026-12-14: Cortex-M33 at 78 MHz, TrustZone. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S3] Alif Semiconductor, Balletto product page, read 2026-12-14: dedicated Cortex-M0+ security CPU and secure enclave. https://alifsemi.com/products/balletto
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: unit cost USD 1.05.
