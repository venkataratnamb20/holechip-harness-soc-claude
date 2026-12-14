# Product requirements document (PRD)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-PRD | 1.0 | Approved | 2026-12-14 | product-manager |

Each product requirement traces to one or more market requirements in docs/business/mrd.md.

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The production chip shall decode the WL-01 assistant model at interactive speed | MR-001 | Must | >= 15 tokens/s at batch 1 with INT4 weights [A1] |
| PR-002 | The chip shall keep typical power during decode inside a fanless budget | MR-002 | Must | <= 2.5 W typical during WL-01 decode [A2] |
| PR-003 | The chip shall attach to the host over PCIe | MR-003 | Must | PCIe Gen3 x4 link trains and passes loopback |
| PR-004 | The software stack shall import the reference workloads from ONNX | MR-004 | Should | 3 of 3 reference workloads import and run without manual edits |
| PR-005 | The chip shall store model weights encrypted on the device | MR-005 | Could | Weights at rest pass an AES-256 known-answer test |
| PR-006 | The pilot tile shall prove the matrix engine on the open PDK | MR-001 | Must | Pilot matrix multiply matches the golden model bit-exactly (pass) |

## Assumptions

- [A1] From WL-01 in docs/business/workload-catalogue.md.
- [A2] Fanless budget assumed from the Hailo-10H typical power class (COMP-hailo-10h).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-14 | product-manager | Approved for G2 |
