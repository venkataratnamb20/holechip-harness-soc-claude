# Competitors: <product name>

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-COMPETITORS | 0.1 | Draft | <YYYY-MM-DD> | competitive-analyst |

Project: <project> · Segment: <segment from the MRD> · As of: <as_of from npu-state show --json>

<!-- Template from the datasheet-mining skill. The two rows in the Competitor
     table are EXAMPLE rows: real products, checked against the cited pages on
     2026-12-13, kept to show the conventions. Re-verify or replace them, and
     replace every <placeholder> in this file, before gate G1. -->

## Method

- One row per product (one silicon SKU, or one IP configuration) in the segment named above; module and card versions of the same chip share the chip's row.
- Numbers are copied as the source states them, in normalised units: TOPS (dense, at the precision named first in Precision), W, GB, GB/s. Unknown values are `n/a`, never blank and never guessed.
- Power (W) carries its basis after the number: `typ`, `max`, `TDP` or `board`.
- A value that the source does not state but that is derived from it carries an `[A#]` tag that names the formula.
- Confidence: `High` = vendor datasheet or databook that states the conditions, or an MLPerf-audited result; `Medium` = vendor page, brief or press release without full conditions; `Low` = third-party report, estimate, pre-silicon or unresolved conflict.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-hailo-10h | Hailo | Hailo-10H | Edge accelerator (EXAMPLE) | n/a | 20 | INT8; INT4 (40) | 2.5 typ | 8.0 [A1] | LPDDR4/4X, 4 or 8 GB on the M.2 module | PCIe Gen3 x4 (M.2 Key M module) | TensorFlow, TFLite, Keras, PyTorch, ONNX | [S1], [S2] | Medium |
| COMP-nxp-ara240 | NXP | Ara240 | Edge accelerator (EXAMPLE) | n/a | n/a | not stated; vendor quotes 40 eTOPS | 6.5 typ | n/a | LPDDR4 up to 16 GB | PCIe Gen4 x4; USB 3.2 Gen 1 | Ara SDK, eIQ; TensorFlow, PyTorch, ONNX | [S3] | Medium |

## Gaps and conflicts

- COMP-nxp-ara240: the fact sheet defines eTOPS only as "equivalent TOPS", so Peak TOPS and TOPS/W stay `n/a` [S3].
- COMP-hailo-10h: process node not stated on either page [S1] [S2].

## Sources

- [S1] Hailo, "Hailo-10H AI accelerator" product page, https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ (accessed 2026-12-13)
- [S2] Hailo, "Hailo-10H M.2 generative AI acceleration module" product page, https://hailo.ai/products/ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/ (accessed 2026-12-13)
- [S3] NXP, "Ara240 discrete NPU" fact sheet, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-13)

## Assumptions

- [A1] TOPS/W derived as Peak TOPS (INT8) ÷ typical power from the same row; the vendor does not state TOPS/W, and peak compute and typical power need not share conditions, so treat it as optimistic.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | <YYYY-MM-DD> | competitive-analyst | First draft (EXAMPLE) |
