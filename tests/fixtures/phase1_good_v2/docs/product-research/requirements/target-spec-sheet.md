# Target spec sheet

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-SPEC | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** Hole-N1 edge NLP inference NPU
**Revision:** 0.3
**Date:** 2026-12-14
**Status:** Target

These are targets for the production chip, not measured values. Basis gives the source (`[S#]`), assumption (`[A#]`), workload (`WL-`) or competitor (`COMP-`) behind each row.

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Peak INT8 compute | — | 8 | — | TOPS | 1 GHz core clock | REQ-PERF-002 | [A1] | Medium |
| SPEC-002 | Compute | Decode rate on WL-01 | 15 | — | — | tokens/s | Batch 1, 512 in, 128 out | REQ-PERF-001 | WL-01 | Medium |
| SPEC-003 | Numerics | Matrix-engine precision | — | INT4 weights × INT8 activations | — | — | Matrix engine | REQ-NUM-001 | WL-01 | High |
| SPEC-004 | Memory | On-chip SRAM | 4 | — | — | MB | Weight and KV-cache tiles | REQ-MEM-001 | [A2] | Medium |
| SPEC-005 | Memory | External memory bandwidth | 34 | — | — | GB/s | LPDDR4X, 64-bit | REQ-MEM-002 | [A3] | Medium |
| SPEC-006 | Interfaces | Host link | — | PCIe Gen3 x4 | — | — | Endpoint | REQ-IF-001 | COMP-hailo-10h | High |
| SPEC-007 | Power | Typical decode power | — | 2.0 | 2.5 | W | WL-01 decode, 25 °C ambient | REQ-PWR-001 | [A4] | Medium |
| SPEC-008 | Power | Retention power | — | — | 10 | mW | Retention state | REQ-PWR-002 | [A5] | Low |
| SPEC-009 | Clock | Core clock | — | 1.0 | — | GHz | Typical corner | REQ-CLK-001 | [A1] | Medium |
| SPEC-010 | Process | Pilot process | — | IHP SG13G2 (130 nm SiGe BiCMOS) | — | — | Pilot tile | REQ-PROC-001 | [S1] | High |
| SPEC-011 | Software | Model import | — | ONNX | — | — | WL-01 to WL-03 | REQ-SW-001 | [A6] | Medium |
| SPEC-012 | Security | Weight encryption | — | AES-256 | — | — | Weights at rest | REQ-SEC-001 | [A7] | Low |
| SPEC-013 | Debug | Debug port | — | IEEE 1149.1 JTAG | — | — | Bring-up | REQ-DBG-001 | [A8] | High |

## Sources

- [S1] IHP Open PDK (SG13G2): https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] Peak compute = MAC count × 2 operations × clock; the S4 architecture fixes the MAC count.
- [A2] Sized to hold decode tiles of WL-01; the S4 roofline confirms it.
- [A3] From docs/requirements/interfaces.md (LPDDR4X, 64-bit).
- [A4] From docs/requirements/ppa-budget.md.
- [A5] From docs/requirements/power-states.md.
- [A6] ONNX chosen for framework neutrality.
- [A7] AES-256 chosen as the common weight-protection cipher.
- [A8] JTAG chosen for open-tool support (OpenOCD).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | requirements-engineer | First draft |
| 1.0 | 2026-12-14 | requirements-engineer | Approved for G2 |
