# Competitive brief

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-BRIEF | 1.0 | Approved | 2026-12-10 | competitive-analyst |

## Position

Hole-N1 competes with edge accelerators that already run small language models: Hailo-10H claims more than 10 tokens/s on 2B-parameter models at 2.5 W typical [S1], and NXP Ara240 claims 14 tokens/s on Llama2-7B at 6.5 W typical [S2].

## Gaps we must close

- Efficiency: match the 4 tokens/s/W class of the leader [S1].
- Host link: offer PCIe like every competitor in the table [S1][S2].

## Where we win

- Openness and auditability (scorecard criterion weight 0.15) [A1].
- Native transformer operators, so no work falls back to the host.

## Sources

- [S1] Hailo-10H product page: https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
- [S2] NXP Ara240 fact sheet: https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf

## Assumptions

- [A1] Weight chosen by the product manager; see docs/competition/scorecard.md.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | competitive-analyst | First draft |
| 1.0 | 2026-12-10 | competitive-analyst | Approved for G1 |
