# Competitors

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-COMPETITORS | 1.0 | Approved | 2026-12-10 | competitive-analyst |

Edge NLP inference accelerators. Values are the vendors' published figures; `n/a` means the source does not state the value.

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-hailo-10h | Hailo | Hailo-10H | Edge accelerator | n/a | 40 (INT4), 20 (INT8) | INT4, INT8 | 2.5 (typ) | 16 (INT4, derived) | LPDDR4/4X, 4–8 GB on M.2 | PCIe Gen3 x4 | Dataflow Compiler, HailoRT | [S1] | High |
| COMP-nxp-ara240 | NXP | Ara240 DNPU | Edge accelerator | n/a | 40 (eTOPS) | n/a | 6.5 (typ) | 6.2 (derived) | Up to 16 GB LPDDR4 | PCIe Gen4 x4, USB 3.2 | Ara SDK, eIQ | [S2] | Medium |
| COMP-deepx-dx-m1 | DEEPX | DX-M1 | Edge accelerator | n/a | 25 (INT8) | INT8 | n/a | n/a | n/a | n/a | DXNN SDK | [S3] | Medium |
| COMP-coral-edge-tpu | Google | Coral Edge TPU | Edge baseline | n/a | 4 (INT8) | INT8 | 2 (derived) | 2 | None | PCIe Gen2 x1, USB 2.0 | TFLite | [S4] | High |

Derived values divide peak TOPS by typical power from the same source.

## Sources

- [S1] Hailo-10H product page: https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
- [S2] NXP Ara240 fact sheet: https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S3] DEEPX products explained: https://newsroom.deepx.ai/insights/deepx-products-explained-simply
- [S4] Coral Accelerator Module datasheet: https://www.coral.ai/static/files/Coral-Accelerator-Module-datasheet.pdf

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | competitive-analyst | First draft |
| 1.0 | 2026-12-10 | competitive-analyst | Approved for G1 |
