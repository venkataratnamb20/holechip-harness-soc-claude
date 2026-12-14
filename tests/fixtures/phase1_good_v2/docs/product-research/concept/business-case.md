# Business case: Hole-N1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| HOLEN1-PR-BIZCASE | 1.0 | Approved | 2026-12-10 | product-manager |

## Summary

Hole-N1 is an edge NPU that runs small language models on the device. The pilot tile proves the compute array on the open IHP SG13G2 PDK [S1]; the production chip targets a SAM of USD 75 M per year [A1].

## Why now

Small language models in the few-billion-parameter range run at interactive rates on edge accelerators today [S2], so buyers already compare tokens per second and per watt.

## Investment and return

- Pilot NRE: USD 15 k [A2].
- Production NRE: USD 2.0 M, break-even near 133 k units [A3].

## Recommendation

Proceed to competitor analysis (S2) and requirements (S3).

## S2 refresh

The S2 scorecard keeps Hole-N1 ahead on tokens per joule against the Hailo-10H class [S2]; the SAM and break-even assumptions stand unchanged [A1] [A3].

## Sources

- [S1] IHP Open PDK (SG13G2): https://github.com/IHP-GmbH/IHP-Open-PDK
- [S2] Hailo-10H product page (2B-parameter models above 10 tokens/s): https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/

## Assumptions

- [A1] From docs/business/market-sizing.md.
- [A2] From docs/business/nre-cost-model.md (pilot).
- [A3] From docs/business/nre-cost-model.md (production).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | product-manager | First draft |
| 1.0 | 2026-12-10 | product-manager | Approved for G1 |
