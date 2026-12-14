# Workload catalogue

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-WORKLOADS | 1.0 | Approved | 2026-12-10 | product-manager |

Reference workloads for the edge NLP NPU. Targets are planning values for the production chip; the pilot tile runs reduced versions.

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | On-device assistant chat | Phi-4-mini | 3.8B | INT4 weights, INT8 activations | 512 | 128 | 1 | Decode tokens/s | >= 15 [A1] | MLPerf Client [S1] |
| WL-02 | Short-command intent model | BERT-base | 110M | INT8 | 128 | n/a | 1 | Latency per query (ms) | <= 20 [A2] | [S2] |
| WL-03 | Speech transcription encoder | Whisper-small encoder | 244M | INT8 | 1500 frames | n/a | 1 | Real-time factor | <= 0.2 [A3] | [S3] |

## Sources

- [S1] MLPerf Client benchmark (Phi-4-mini task): https://mlcommons.org/benchmarks/client/
- [S2] BERT paper, base model size: https://arxiv.org/abs/1810.04805
- [S3] Whisper model card, model sizes: https://github.com/openai/whisper

## Assumptions

- [A1] Interactive chat feels fluent at or above a reading-speed decode rate.
- [A2] Command intent must finish well inside a human-perceptible delay.
- [A3] Transcription must run several times faster than real time to leave headroom for the decoder.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-10 | product-manager | Approved for G1 |
