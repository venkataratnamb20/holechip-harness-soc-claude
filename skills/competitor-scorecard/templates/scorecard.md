# Competitor scorecard: <product name>

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-SCORECARD | 0.1 | Draft | <YYYY-MM-DD> | competitive-analyst |

Project: <project> · Segment: <primary segment from the MRD> · Profile: <profile from npu-state show --json>

<!-- Template from the competitor-scorecard skill. Rows marked (EXAMPLE) are
     sample content: the product columns reuse the datasheet-mining template's
     sample rows and every score is a sample judgement, not an assessment of
     those products. Replace every (EXAMPLE) row and <placeholder>, then rerun
     scorecard.py totals --write. scorecard.py check fails while any remain. -->

## Method

- Products: every `COMP-` ID from `competitors.md` that sells into the segment above, plus `OURS` (our target from the MRD and workload catalogue).
- Scores: on a 0–10 scale per criterion. Quantitative criteria use `10 × value ÷ best` (or `10 × best ÷ value` when lower is better) on the Normalized column of `benchmarks.md`; qualitative criteria use the rubric anchors in `## Assumptions` [A1].
- Weights: the project profile's column of the criteria set chosen below [A2]; they sum to 1.00.
- Evidence confidence: each product's weighted total is multiplied by the multiplier for its confidence [A3]. `OURS` is `Low` until a performance model or silicon backs the target.

## Criteria set

LLM decoder set (EXAMPLE). The skill's `references/scoring-method.md` also defines edge LLM + vision module, vision/CNN, camera SoC, always-on tiny ML, wireless MCU, MCU/root-of-trust and automotive ADAS sets; pick the one that matches the workload catalogue before scoring [A2].

## Scorecard

| Criterion | Weight | COMP-hailo-10h | COMP-nxp-ara240 | OURS |
| --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) (EXAMPLE) | 0.20 | 5 | 6 | 7 |
| Energy efficiency (tokens/J) (EXAMPLE) | 0.20 | 7 | 5 | 8 |
| Memory system (bandwidth, capacity, KV cache) (EXAMPLE) | 0.20 | 5 | 7 | 7 |
| Numerics (INT4/INT8/FP8, accuracy retention) (EXAMPLE) | 0.10 | 6 | 4 | 8 |
| Software and model coverage (EXAMPLE) | 0.15 | 7 | 6 | 4 |
| Integration (host interface, form factor) (EXAMPLE) | 0.10 | 7 | 7 | 6 |
| Cost, area and availability (EXAMPLE) | 0.05 | 7 | 6 | 3 |

## Score basis

| Criterion | COMP-hailo-10h | COMP-nxp-ara240 | OURS |
| --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) (EXAMPLE) | BM-01, BM-02 | BM-03 | <MR-NNN / WL-NN> |
| Energy efficiency (tokens/J) (EXAMPLE) | BM-01 | BM-03 | <MR-NNN> |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-hailo-10h | Medium | competitors.md row: vendor pages without test conditions (EXAMPLE) |
| COMP-nxp-ara240 | Medium | competitors.md row: vendor fact sheet without test conditions (EXAMPLE) |
| OURS | Low | target from <MR-NNN> and <WL-NN>; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3]; change a value here and rerun `scorecard.py totals --write`.

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

Default weights of the LLM decoder criteria set [A2]. Column naming rule: one column per profile, headed `<Profile> weight` with the `profile` from `npu-state show --json` capitalised: `Edge weight`, `Client weight`, `Datacenter weight` or `Embedded weight` (an embedded project adds an `Embedded weight` column; the always-on tiny ML and MCU/root-of-trust sets in the skill's `references/scoring-method.md` have one). Only the project profile's column matters; if it is missing, the Scorecard's own Weight column stands for it. Fill other columns for a sensitivity view or delete them.

| Criterion | Edge weight | Client weight | Datacenter weight |
| --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | 0.20 | 0.20 | 0.25 |
| Energy efficiency (tokens/J) | 0.20 | 0.20 | 0.15 |
| Memory system (bandwidth, capacity, KV cache) | 0.20 | 0.15 | 0.20 |
| Numerics (INT4/INT8/FP8, accuracy retention) | 0.10 | 0.10 | 0.10 |
| Software and model coverage | 0.15 | 0.20 | 0.15 |
| Integration (host interface, form factor) | 0.10 | 0.05 | 0.10 |
| Cost, area and availability | 0.05 | 0.10 | 0.05 |

## MVP comparison

When the MRD declares an MVP scale (for example a pilot tile that keeps the architecture but shrinks the array, memory or host interface), list the criteria the MVP scales on purpose. `scorecard.py gaps` marks their gaps `Gap (MVP scale)`, and the brief compares them on a normalised basis as well as absolute. Without an MVP scale, delete this section.

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) (EXAMPLE) | yes | per mm² |
| Integration (host interface, form factor) (EXAMPLE) | yes | n/a (pilot host interface) |
| Cost, area and availability (EXAMPLE) | no | absolute |

Normalised values come from `benchmarks.md` through `normalize.py derive --area-mm2`, `--watts` or `--price-usd`:

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Decode tokens/s on <WL-NN> (EXAMPLE) | per mm² | <BM-NN value> | <derived value> | <COMP-…> | <derived value> | <BM-NN, A#> |

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-hailo-10h | 6.10 | Medium | 0.85 | 5.19 |
| 2 | COMP-nxp-ara240 | 5.90 | Medium | 0.85 | 5.02 |
| 3 | OURS | 6.55 | Low | 0.70 | 4.58 |

### Adjusted totals by segment profile

| Product | Edge | Client | Datacenter |
| --- | --- | --- | --- |
| COMP-hailo-10h | 5.19 | 5.27 | 5.10 |
| COMP-nxp-ara240 | 5.02 | 4.93 | 5.06 |
| OURS | 4.58 | 4.38 | 4.55 |

## Sources

- [S1] `docs/product-research/competition/competitors.md` (Competitor table, confidence per product)
- [S2] `docs/product-research/competition/benchmarks.md` (Normalized results behind the performance and efficiency scores)

## Assumptions

- [A1] Rubric anchors for qualitative criteria (agree them before scoring): Software 0 = no public toolchain, 5 = vendor compiler with ONNX import, 10 = upstream support in llama.cpp, ONNX Runtime and vLLM; Integration 0 = custom interface only, 10 = standard host interface and form factor with drivers for the target OS.
- [A2] Criteria set and segment weights are the competitor-scorecard skill's configurable defaults for the LLM decoder set, not an industry standard; adjust them from the MRD before scoring.
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | <YYYY-MM-DD> | competitive-analyst | First draft (EXAMPLE) |
