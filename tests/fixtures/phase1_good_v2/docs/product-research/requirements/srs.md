# System requirements specification (SRS)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

Requirement IDs follow `REQ-<AREA>-NNN`. Every requirement uses "shall", starts its title with [Pilot], [Prod] or [Both], names an owner subagent, and has a measurable acceptance criterion and a verification method (test, analysis, inspection, demonstration or simulation).

## Performance and compute

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Decode rate | The NPU shall decode WL-01 at 15 tokens/s or more at batch 1. | Interactive chat on the device | PR-001 | chief-architect | Must | >= 15 tokens/s on WL-01 with 512 input tokens | Test | Approved |
| REQ-PERF-002 | [Prod] Peak compute | The NPU shall provide at least 8 TOPS of peak INT8 compute. | Prefill of WL-01 within the latency budget | PR-001 | chief-architect | Must | >= 8 TOPS at the nominal clock | Analysis | Approved |
| REQ-CLK-001 | [Prod] Core clock | The NPU core shall run at 1 GHz at the typical corner on the production node. | Sets peak compute with the MAC count | PR-001 | chief-architect | Must | >= 1 GHz at the typical corner | Analysis | Approved |
| REQ-NUM-001 | [Both] Mixed precision | The matrix engine shall execute INT4-weight by INT8-activation multiplies. | Halves weight traffic during decode | PR-001 | chief-architect | Must | pass: bit-exact with the golden model on WL-01 layers | Simulation | Approved |

## Memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] On-chip SRAM | The NPU shall provide at least 4 MB of on-chip SRAM for weight and KV-cache tiles. | Keeps decode tiles on chip | PR-001 | chief-architect | Must | >= 4 MB in the floorplan | Inspection | Approved |
| REQ-MEM-002 | [Prod] External bandwidth | The NPU shall connect to LPDDR4X with at least 34 GB/s of peak bandwidth. | Decode of WL-01 reads about 1.9 GB of weights per token | PR-001 | chief-architect | Must | >= 34 GB/s peak | Analysis | Approved |

## Power, interfaces, software, security, process and debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Decode power | The NPU shall consume no more than 2.5 W typical during WL-01 decode. | Fanless device budget | PR-002 | chief-architect | Must | <= 2.5 W at 25 °C ambient | Test | Approved |
| REQ-PWR-002 | [Prod] Retention power | The NPU shall offer a retention state that draws no more than 10 mW. | Always-on devices idle most of the time | PR-002 | requirements-engineer | Should | <= 10 mW in retention | Test | Approved |
| REQ-IF-001 | [Prod] Host link | The NPU shall provide a PCIe Gen3 x4 endpoint. | Standard attach to host processors | PR-003 | requirements-engineer | Must | Link trains at 8 GT/s on 4 lanes (pass) | Test | Approved |
| REQ-SW-001 | [Both] Model import | The software stack shall import the ONNX models of WL-01 to WL-03 without manual edits. | Time to deploy | PR-004 | requirements-engineer | Should | 3 of 3 models import and run (pass) | Demonstration | Approved |
| REQ-SEC-001 | [Prod] Weight encryption | The NPU shall decrypt AES-256 encrypted weights before use. | Protects OEM model IP | PR-005 | requirements-engineer | Could | pass all AES-256 known-answer vectors | Test | Proposed |
| REQ-PROC-001 | [Pilot] Pilot process | The pilot tile shall be fabricated on the IHP SG13G2 open PDK. | Open, low-cost proof of the matrix engine | PR-006 | chief-architect | Must | pass: shuttle accepts the GDS | Inspection | Approved |
| REQ-DBG-001 | [Both] Debug port | The NPU shall provide an IEEE 1149.1 JTAG port for bring-up. | Silicon debug and scan access | PR-006 | requirements-engineer | Should | pass: IDCODE reads back over JTAG | Test | Approved |

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | requirements-engineer | First draft |
| 1.0 | 2026-12-14 | requirements-engineer | Approved for G2 |
