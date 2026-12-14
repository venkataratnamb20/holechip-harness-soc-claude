# Product ideation

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-IDEATION | 1.0 | Approved | 2026-12-10 | product-manager |

Candidates were scored on Value, Feasibility and Differentiation from one (weak) to five (strong). Score is the product of the three.

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Edge NPU card for small language models | Cloud inference adds latency, cost and privacy exposure for on-device assistants | Industrial and consumer device OEMs | 5 | 3 | 4 | 60 | Pursue |
| IDEA-02 | Keyword-spotting micro-NPU | Always-on wake-word detection drains battery on a general-purpose MCU | Wearable makers | 3 | 5 | 2 | 30 | Park |
| IDEA-03 | Datacenter LLM accelerator | Token cost of large-model serving | Cloud operators | 5 | 1 | 2 | 10 | Drop |

## Decision

IDEA-01 goes forward: it serves the edge segment the harness targets and can be proven with a small pilot tile on an open PDK [S1][A1]. IDEA-02 is parked as a possible derivative. IDEA-03 needs advanced nodes and HBM and is out of reach for an open-PDK program.

## Sources

- [S1] IHP Open PDK (SG13G2): https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] A pilot tile on a multi-project shuttle is enough to prove the compute array and the gate flow; production PPA comes from a later node.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-10 | product-manager | Approved for G1 |
