# Competitive brief: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-COMPETITIVE-BRIEF | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: edge-llm-m2 · Segment: M.2 AI accelerator modules for industrial PCs, edge boxes and PCs · MVP scale: half the Hailo-10H compute, 4 GB LPDDR4X on a 64-bit bus, M.2 2280, Linux hosts (MRD `## MVP scope`)

## Landscape

- Seven M.2-module products sell into the segment today [S1]: four with external DRAM that market LLMs or could hold a 3B model (COMP-hailo-10h, COMP-nxp-ara240, COMP-edgecortix-sakura-ii, COMP-axelera-ai-metis in its M.2 Max form) plus COMP-deepx-dx-m1 (4 GB, no LLM claim), and two vision-only modules without DRAM (COMP-hailo-8, COMP-memryx-mx3).
- On adjusted totals COMP-nxp-ara240 leads (5.91), then COMP-axelera-ai-metis (5.29) and COMP-hailo-10h (4.37); OURS ranks sixth (3.48) because its evidence is a target, not silicon. On raw totals OURS ranks fourth (4.97), just behind COMP-hailo-10h (5.14) [S2][A1].
- No product has an MLPerf result; every LLM figure is a vendor claim or a third-party measurement. The only measurement on the 3B basis is the Hailo-10H at 2.60 tokens/s, slower than the 4.78 tokens/s of the Raspberry Pi 5 CPU it was attached to [S3].

## Positioning

Generated with `scorecard.py quadrant` from the scorecard (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Edge M.2 module positioning
    x-axis Low Energy efficiency --> High Energy efficiency
    y-axis Low LLM performance --> High LLM performance
    quadrant-1 Strong on both
    quadrant-2 LLM performance only
    quadrant-3 Weak on both
    quadrant-4 Energy efficiency only
    COMP-hailo-10h: [0.32, 0.13]
    COMP-hailo-8: [0.15, 0.00]
    COMP-axelera-ai-metis: [0.59, 0.30]
    COMP-deepx-dx-m1: [0.60, 0.20]
    COMP-nxp-ara240: [0.60, 1.00]
    COMP-edgecortix-sakura-ii: [0.30, 0.30]
    COMP-memryx-mx3: [0.15, 0.00]
    OURS: [0.65, 0.40]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Larger LLMs at a stated 14 tokens/s | COMP-nxp-ara240 | Llama2-7B at 14 tokens/s, up to 16 GB, 6.5 W typical (BM-08) [S1][S3] | Sets the LLM bar at 7B; NXP's channel reaches the same industrial OEMs. The claim exceeds a 64-bit LPDDR4 ceiling, so its conditions are unknown (BM-08 sanity check) [S3] |
| Hailo software catching up | COMP-hailo-10h | Claims over 10 tokens/s on 2B models (BM-03) against 2.60 measured on 3B (BM-01); the most mature SDK and three host OSes [S1][S3] | A firmware update could close most of the decode gap OURS targets, in an established module at USD 130 (HAT) [S1] |
| Memory size and bandwidth | COMP-edgecortix-sakura-ii, COMP-axelera-ai-metis | 16 GB at up to 68 GB/s; Metis M.2 Max up to 16 GB with double the M.2's bandwidth [S1] | A 16 GB module runs 7-8B models the MVP cannot hold; OURS is 4 GB by design |
| Vision throughput per dollar | COMP-axelera-ai-metis, COMP-deepx-dx-m1 | 272.3 and 154.8 YOLO11m-eq frames/s (BM-13, BM-11) against 50 for OURS [S3] | Boxes that are mostly camera analytics will pick a vision-first module |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s on the 3B basis) | 0.20 | 4 | COMP-nxp-ara240 | 10 | -6 | Gap (MVP scale) |
| Vision throughput (YOLO11m-eq frames/s) | 0.10 | 1.8 | COMP-axelera-ai-metis | 10 | -8.2 | Gap (MVP scale) |
| Energy efficiency (tokens/J and frames/s per W) | 0.15 | 6.5 | COMP-deepx-dx-m1 | 6 | +0.5 | Parity |
| Memory system (bandwidth, capacity) | 0.15 | 3.8 | COMP-axelera-ai-metis | 10 | -6.2 | Gap (MVP scale) |
| Numerics (INT4/INT8, accuracy retention) | 0.05 | 8 | COMP-memryx-mx3 | 8 | 0 | Parity |
| Software and model coverage | 0.15 | 3 | COMP-hailo-10h | 8 | -5 | Gap (MVP scale) |
| Integration (host interface, form factor, host OS) | 0.10 | 6 | COMP-hailo-8 | 10 | -4 | Gap |
| Cost (module price) | 0.10 | 10 | COMP-hailo-10h | 9 | +1 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Decode tokens/s on the 3B basis | 8 (MR-001) [S3] | COMP-nxp-ara240 | 20.1 3B-eq, scaled claim [S3] | WL-01, BM-08, BM-15 |
| Decode tokens/s measured on Llama 3.2 3B | 8 (MR-001) [S3] | COMP-hailo-10h | 2.60 [S3] | WL-01, BM-01 |
| Tokens/J on the 3B basis | 2.5 (WL-10) [S3] | COMP-nxp-ara240 | 3.1 3B-eq, scaled claim [S3] | WL-10, BM-09, BM-17 |
| YOLO11m-eq frames/s | 50 (MR-004) [S3] | COMP-axelera-ai-metis | 272.3 [S3] | WL-11, BM-13, BM-18 |
| List-equivalent price | USD 117 (MR-011) [A2] | COMP-hailo-10h | USD 130 (HAT) [S1] | [S1], [A2] |

### Deliberate MVP scaling

The gaps marked `Gap (MVP scale)` follow from the declared scale; on their normalised basis [S2]:

| Gap | Why it is deliberate | Normalised comparison |
| --- | --- | --- |
| LLM performance | Half the Hailo-10H compute and a 4 GB, 64-bit memory instead of 16 GB [S1][S2] | Per W: 2.5 against 3.1 tokens/J (COMP-nxp-ara240, scaled claim); per USD 100: 6.8 against 2.0 tokens/s (COMP-hailo-10h, the only priced LLM module with a 3B measurement) |
| Vision throughput | The compute scale gives 50 YOLO11m frames/s, enough for four cameras of YOLO11s at 30 frames/s (WL-13) | Per W: 15 against 31.0 (COMP-deepx-dx-m1); per USD 100: 42.7 against 103.0 (COMP-axelera-ai-metis): a real gap, not only scale |
| Memory system | 4 GB is the lower Hailo-10H option, for 1-3B models [S1] | Per USD 100: 3.4 GB against 3.2 GB (COMP-edgecortix-sakura-ii 8 GB): parity |
| Software and model coverage | Linux only in the MVP, a new runtime | No normalised basis; a real gap to close with an open-runtime backend |

Integration (-4) is a real gap: one key and length option and one host OS against Hailo's three keys and three OSes.

## Recommended positioning

Position the module as the lowest-cost way to run 1-3B assistants on the module in a fanless M.2 2280 slot, with camera analytics alongside, for Linux edge boxes and IPCs: lead on decode tokens/s per dollar against the priced LLM modules and on price, accept that 16 GB modules run larger models and vision-first modules run more cameras. The lead rests on Low-confidence targets and does not survive the evidence discount (OURS ranks sixth adjusted, fourth raw), so the S4 performance model must confirm 8 tokens/s on Llama 3.2 3B within 3 W before the claim is made externally. Close the software gap with an upstream runtime backend; it weighs 0.15 and is the largest gap that is not scale.

## Differentiators for the MRD

- **Price (scorecard lead, +1.0 on Cost vs COMP-hailo-10h).** A list-equivalent USD 117 against USD 130 for the Hailo-10H HAT and USD 149 to USD 264 for the other priced modules (COMP-memryx-mx3, COMP-deepx-dx-m1, COMP-edgecortix-sakura-ii, COMP-axelera-ai-metis) [S1][A2]. Marginal at one point; it holds only if the volume ASP of USD 90 holds.
- **3B decode per dollar (lead over the priced LLM modules, normalised MVP basis).** 6.8 tokens/s per USD 100 on Llama 3.2 3B against 2.0 for COMP-hailo-10h (BM-01, BM-15) [S2][S3]; COMP-nxp-ara240 publishes no price, so it is outside this comparison.
- **LLM decode within the 5 W class (lead over a named subset).** Among modules of at most 5 W (COMP-hailo-10h, COMP-hailo-8, COMP-deepx-dx-m1, COMP-memryx-mx3), OURS scores 4.0 on LLM performance against at most 2 (COMP-deepx-dx-m1), from a 34.1 GB/s memory path; it trails COMP-nxp-ara240 (6.5 W) on the scaled claim [S2].
- **Openness of the engine (non-scorecard axis).** The Sky130 pilot publishes the RTL, golden model and bit-exact test vectors of the softmax, RMSNorm and SiLU units (WL-18); no competitor in `competitors.md` publishes its engine [S1].

## Sources

- [S1] `docs/product-research/competition/competitors.md` version 0.1: Competitor table, prices seen, gaps and conflicts.
- [S2] `docs/product-research/competition/scorecard.md` version 0.1: scores, weighted totals, gaps, MVP comparison and quadrant.
- [S3] `docs/product-research/competition/benchmarks.md` version 0.1: BM-01 to BM-19 and the sanity checks.

## Assumptions

- [A1] Totals use the skill's default evidence multipliers (High 1.00, Medium 0.85, Low 0.70) and the weights recorded in the scorecard's assumptions.
- [A2] OURS list-equivalent price of USD 117 = the USD 90 volume ASP × 1.3 for a distributor margin (scorecard [A6]); competitor prices are single-unit.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: landscape, positioning, threats, gaps, MVP scaling and four differentiators |
| 0.2 | 2026-12-14 | competitive-analyst | Pre-gate review: evidence tags added to the KPI and MVP-scaling tables |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
