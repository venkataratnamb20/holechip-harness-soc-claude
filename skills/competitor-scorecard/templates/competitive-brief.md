# Competitive brief: <product name>

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-COMPETITIVE-BRIEF | 0.1 | Draft | <YYYY-MM-DD> | competitive-analyst |

Project: <project> · Segment: <primary segment from the MRD> · MVP scale: <from the MRD, or none>

<!-- Template from the competitor-scorecard skill. Every row and bullet marked
     EXAMPLE is sample content generated from the scorecard template's sample
     scores; it shows the shape and tone of a one-page brief. Replace all of
     it, and every <placeholder>, before gate G1. Keep the brief to one page. -->

## Landscape

- EXAMPLE: <N> products sell into the <segment> segment today (`competitors.md`) [S1]; this sample compares two of them, COMP-hailo-10h and COMP-nxp-ara240.
- EXAMPLE: on adjusted totals COMP-hailo-10h leads, then COMP-nxp-ara240; OURS has the highest raw total but ranks third because its evidence is a target, not silicon (scorecard `## Weighted totals`) [S2] [A1].
- EXAMPLE: neither sample competitor publishes LLM results on a named model with conditions; both rest on vendor claims (Medium) [S3].

## Positioning

Generated with `scorecard.py quadrant --x Energy --y LLM` from the scorecard (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Positioning edge segment example scores
    x-axis Low Energy efficiency --> High Energy efficiency
    y-axis Low LLM performance --> High LLM performance
    quadrant-1 Strong on both
    quadrant-2 LLM performance only
    quadrant-3 Weak on both
    quadrant-4 Energy efficiency only
    COMP-hailo-10h: [0.70, 0.50]
    COMP-nxp-ara240: [0.50, 0.60]
    OURS: [0.80, 0.70]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Software lead (EXAMPLE) | COMP-hailo-10h | scores 7 vs OURS 4 on software and model coverage [S2] | Heavy criterion in the edge profile; time to deploy decides design wins [A2] |
| Larger memory option (EXAMPLE) | COMP-nxp-ara240 | up to 16 GB LPDDR4 [S1] | Sets the largest model and KV cache that fit |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) (EXAMPLE) | 0.20 | 7 | COMP-nxp-ara240 | 6 | +1 | Lead |
| Energy efficiency (tokens/J) (EXAMPLE) | 0.20 | 8 | COMP-hailo-10h | 7 | +1 | Lead |
| Memory system (bandwidth, capacity, KV cache) (EXAMPLE) | 0.20 | 7 | COMP-nxp-ara240 | 7 | 0 | Parity |
| Numerics (INT4/INT8/FP8, accuracy retention) (EXAMPLE) | 0.10 | 8 | COMP-hailo-10h | 6 | +2 | Lead |
| Software and model coverage (EXAMPLE) | 0.15 | 4 | COMP-hailo-10h | 7 | -3 | Gap |
| Integration (host interface, form factor) (EXAMPLE) | 0.10 | 6 | COMP-hailo-10h | 7 | -1 | Gap (MVP scale) |
| Cost, area and availability (EXAMPLE) | 0.05 | 3 | COMP-hailo-10h | 7 | -4 | Gap |

KPI values behind the scores (fill from `benchmarks.md` and the MRD):

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Decode tokens/s on <WL-NN> (EXAMPLE) | <MR-NNN value> | <COMP-…> | <BM-NN value> | <WL-NN, BM-NN> |
| tokens/J on <WL-NN> (EXAMPLE) | <MR-NNN value> | <COMP-…> | <BM-NN value> | <WL-NN, BM-NN> |

### Deliberate MVP scaling

State which gaps are deliberate MVP scaling (the `Gap (MVP scale)` rows and the scorecard's `## MVP comparison`), and how each compares on its normalised basis; every other gap is a real gap. Without an MVP scale in the MRD, write "No MVP scale declared."

| Gap | Why it is deliberate | Normalised comparison |
| --- | --- | --- |
| Integration (EXAMPLE) | the pilot keeps a simple host interface; the product adds PCIe [A3] | n/a: compared on the production target instead |

## Recommended positioning

EXAMPLE: position OURS as the most energy-efficient edge NPU for on-device LLMs, leading on tokens/J and low-bit numerics, and close the software gap before G2 by committing to upstream runtime support. The lead does not yet survive the evidence discount [A1], so the S4 performance model must confirm the efficiency target before the claim is made externally.

## Differentiators for the MRD

Copy these into `## Differentiators` in `docs/product-research/concept/mrd.md` (product manager). Sample bullets:

- EXAMPLE: Energy efficiency: OURS leads COMP-hailo-10h by one point on tokens/J (scorecard; evidence BM-01, <MR-NNN>) [S2].
- EXAMPLE: LLM performance: OURS leads COMP-nxp-ara240 by one point on decode tokens/s and TTFT (scorecard; evidence BM-03, <WL-NN>) [S2].
- EXAMPLE: Numerics: OURS leads COMP-hailo-10h by two points with INT4 weights and FP8 activations at bounded accuracy loss (scorecard; <MR-NNN>) [S2].

## Sources

- [S1] `docs/product-research/competition/competitors.md` (Competitor table)
- [S2] `docs/product-research/competition/scorecard.md` (Scorecard table, Weighted totals, gap table)
- [S3] `docs/product-research/competition/benchmarks.md` (Benchmark table)

## Assumptions

- [A1] OURS carries Low evidence confidence (the scorecard's multiplier for Low) until an S4 performance model or silicon backs the targets.
- [A2] Criterion weights are the scorecard's project-profile weights.
- [A3] The MVP scale comes from the MRD (EXAMPLE).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | <YYYY-MM-DD> | competitive-analyst | First draft (EXAMPLE) |
