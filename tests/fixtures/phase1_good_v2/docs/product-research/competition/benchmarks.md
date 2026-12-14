# Benchmarks

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-BENCHMARKS | 1.0 | Approved | 2026-12-10 | competitive-analyst |

Published language-model results, normalised to tokens per second per watt of typical device power. Vendor claims are not MLPerf-audited, so confidence is at most Medium.

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-hailo-10h | Vendor LLM claim | 2B-parameter LLM | INT4 | Single stream decode | 10 (lower bound) | tokens/s | 4.0 | tokens/s/W | [S1] | Medium |
| BM-02 | COMP-nxp-ara240 | Vendor LLM claim | Llama2-7B | n/a | Single stream decode | 14 | tokens/s | 2.2 | tokens/s/W | [S2] | Medium |
| BM-03 | COMP-coral-edge-tpu | Vendor datasheet | n/a | INT8 | Peak compute | 4 | TOPS | 2 | TOPS/W | [S3] | High |

## Sources

- [S1] Hailo-10H product page: https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
- [S2] NXP Ara240 fact sheet: https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S3] Coral Accelerator Module datasheet: https://www.coral.ai/static/files/Coral-Accelerator-Module-datasheet.pdf

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | competitive-analyst | First draft |
| 1.0 | 2026-12-10 | competitive-analyst | Approved for G1 |
