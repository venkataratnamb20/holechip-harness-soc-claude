# Risk register: Hole-N1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PRG-RISK | 1.0 | Approved | 2026-12-10 | program-manager |

Owner: `program-manager`. Likelihood and Impact are scored from one (low) to five (high).

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | Shuttle slot slips past the planned tapeout window | 3 | 4 | program-manager | Reserve a slot on two consecutive shuttles; keep the pilot tile small | Shuttle operator announces a delay | Open |
| RISK-002 | Decode throughput target misses because LPDDR bandwidth is lower than assumed | 3 | 5 | chief-architect | Size on-chip SRAM for the KV cache of the reference model; confirm bandwidth in the S4 roofline | Roofline shows decode bound below the PRD target | Open |
| RISK-003 | INT4 weight quantization loses too much accuracy on the reference workloads | 2 | 4 | chief-architect | Keep INT8 weights as a fallback mode in the numerics spec | Golden-model accuracy drop above the PRD limit | Mitigating |
| RISK-004 | Open-source compiler support lags the hardware | 3 | 3 | product-manager | Target ONNX and TVM import first; budget compiler work in the plan | No end-to-end model run by the S4 review | Open |

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | program-manager | First draft |
| 1.0 | 2026-12-10 | program-manager | Approved for G1 |
