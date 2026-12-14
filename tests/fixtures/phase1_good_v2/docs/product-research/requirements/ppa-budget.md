# PPA budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-PPA | 1.0 | Approved | 2026-12-14 | chief-architect |

Power is allocated top-down from REQ-PWR-001 for the production chip; each parent keeps the stated margin of its own budget as headroom [A1]. Metrics follow the `<Quantity> (pilot|production)` convention and only additive metrics are budgeted.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| NPU chip | Typical decode power (production) | 2.5 | W | 10% | — | REQ-PWR-001 |
| Matrix engine | Typical decode power (production) | 1.3 | W | 10% | NPU chip | REQ-PWR-001 |
| On-chip SRAM | Typical decode power (production) | 0.35 | W | 10% | NPU chip | REQ-PWR-001 |
| LPDDR4X controller and PHY | Typical decode power (production) | 0.35 | W | 10% | NPU chip | REQ-PWR-001 |
| PCIe endpoint | Typical decode power (production) | 0.25 | W | 10% | NPU chip | REQ-PWR-001 |
| NPU chip | On-chip SRAM capacity (production) | 4 | MB | 0 | — | REQ-MEM-001 |
| Weight and KV-cache tiles | On-chip SRAM capacity (production) | 3.5 | MB | — | NPU chip | REQ-MEM-001 |
| Activation buffers | On-chip SRAM capacity (production) | 0.5 | MB | — | NPU chip | REQ-MEM-001 |

## Assumptions

- [A1] Split assumed from typical edge accelerator floorplans; the S4 power model replaces it.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | chief-architect | First draft |
| 1.0 | 2026-12-14 | chief-architect | Approved for G2 |
