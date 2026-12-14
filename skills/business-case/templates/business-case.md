# Business case: EXAMPLE product name

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-BUSINESS-CASE | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** EXAMPLE `as_of` from `npu-state show --json`; every source is dated on or before it
**Decision requested at:** G1 Concept approval

<!-- Template from the business-case skill. Lines and rows marked EXAMPLE show the
format only: they reuse the market-sizing and NRE examples. Replace or delete them.
Every number carries an [S#] tag (listed under Sources) or an [A#] tag (listed under
Assumptions). Project files are cited as sources, so tags stay local to this file. -->

## Problem

EXAMPLE: Laptop makers want private, offline assistants on AI PCs, forecast at 143 million shipments in 2026 [S1]. Decode on 8B-class models is memory-bound, so integrated NPUs that share laptop memory cannot hold conversational speed inside the battery budget (IDEA-01, IDEA-05) [S1].

## Solution

EXAMPLE: One transformer engine with hardware softmax and norm units, sold two ways: an M.2 module for laptops (IDEA-01) and NPU IP for client SoCs (IDEA-05). It targets the chat, summarisation and speech workloads WL-01 to WL-08, starting with a pilot tile on an open PDK that runs WL-09 bit-exact [S2].

## MVP scope

EXAMPLE: The first product is a scaled-down module (declared in the ideation [S1] and carried into the MRD).

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| EXAMPLE: Peak compute | Hailo-10H: 20 TOPS INT8 [S8] | 5 TOPS INT8 [S1] | A quarter of the reference [S1] | Keeps the production NRE within the range costed [S4]; decode stays memory-bound [S1] |
| EXAMPLE: Memory | Hailo-10H: LPDDR4/4X [S8] | LPDDR4X, one channel [S1] | Same type, narrower [S1] | Lower module cost; caps decode speed, which WL-01 accepts [S1][S2] |

## Why now

- EXAMPLE: The MLPerf Client v2.5 base models are 8B-class and smaller, so buyers now compare client NPUs on these workloads [S6].
- EXAMPLE: Open shuttles make a pilot tile affordable: USD 273.11 K to USD 461.83 K including people [S4].

## Market

EXAMPLE: Module segment for the model year: TAM USD 57.25 M, SAM USD 22.90 M, SOM by year 3 between USD 0.57 M and USD 2.29 M; confidence Low [S3].

## Competition summary

EXAMPLE (S1 draft): TI's NPU guide says its NPU supports CNNs and MLPs better than transformers [S5], and the team's competitor notes found no edge NPU that documents hardware softmax or normalisation [A3]. S2 completes this section from `docs/product-research/competition/competitive-brief.md` and the weighted totals in `docs/product-research/competition/scorecard.md`, naming the `COMP-` products that bound the opportunity.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| EXAMPLE: Pilot NRE, open PDK | USD 273.11 K to USD 461.83 K [S4] | NRE model, pilot scenarios |
| EXAMPLE: Production NRE, deferred track | USD 10.35 M to USD 14.82 M [S4] | NRE model, sensitivity table; estimates, not quotes |
| EXAMPLE: Unit economics, production module | ASP USD 40, unit cost USD 15, margin USD 25 [S4] | NRE model, economics block |

## Value scenarios

EXAMPLE arithmetic: units a year = SOM ÷ ASP; gross profit a year = units × unit margin; years to recover = production NRE ÷ gross profit, using the base production NRE of USD 12.22 M [S4]. The scenarios ignore the cost of capital, price erosion and the ramp before year 3 [A1].

| Scenario | SOM in the third year | Units a year | Gross profit a year | Years to recover production NRE |
| --- | --- | --- | --- | --- |
| EXAMPLE: Low | USD 0.57 M [S3] | 14.3 K [S3][S4] | USD 0.36 M [S3][S4] | 34 [S3][S4][A1] |
| EXAMPLE: Base | USD 1.14 M [S3] | 28.6 K [S3][S4] | USD 0.72 M [S3][S4] | 17 [S3][S4][A1] |
| EXAMPLE: High | USD 2.29 M [S3] | 57.2 K [S3][S4] | USD 1.43 M [S3][S4] | 8.5 [S3][S4][A1] |

EXAMPLE (no unit revenue): for an open-source, academic or internal project, the same low, base and high rows hold adopters a year (designs, tape-outs, users or courses), the displaced licence value where market sizing argued one, and the cost per adopter from the NRE model, followed by the strategic value in prose; payback does not apply.

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- EXAMPLE: RISK-001: module attach rate below the market-sizing assumption, so SOM stays small.
- EXAMPLE: RISK-002: production NRE rests on estimates, not foundry, IP or EDA quotes.
- EXAMPLE: RISK-003: the pilot misses the chosen shuttle deadline.
- EXAMPLE: RISK-004: pilot chips are on loan and cannot be used in paid demos.
- EXAMPLE: RISK-005: no runtime path into the client benchmark runtimes, so buyers cannot compare the module.

## S2 refresh

- EXAMPLE: Refreshed after S2 from the competitive brief `docs/product-research/competition/competitive-brief.md` and the scorecard `docs/product-research/competition/scorecard.md`.
- EXAMPLE: Weighted totals for the client profile: OURS 7.4 against 6.9 for the leading competitor, COMP-hailo-10h [S7].
- EXAMPLE: Positioning: the only client NPU in the scorecard with hardware non-GEMM units and published tokens per joule, behind the leader on software maturity [S7].
- EXAMPLE: What changed: the competition summary now cites the brief; the recommendation is unchanged, and RISK-005 (runtime support) moved up [S7].

## Recommendation

EXAMPLE: **Go with conditions** for the pilot and **No-go** for the production track as costed today.

- Pilot (open PDK): Go, once G1 confirms the differentiators in S2; the pilot costs at most USD 461.83 K [S4] and retires the architecture risk.
- Production: No-go until two conditions hold, each checked at G1 or a later review: (1) buyer evidence gathered in S2 supports an attach rate at least as high as the high case in market sizing [S3]; (2) quotes bring the production NRE low enough to recover within the product life the team states [A2].

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1 (EXAMPLE), citing Gartner's AI PC forecast of 143 million units in 2026.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1 (EXAMPLE): workloads WL-01 to WL-09.
- [S3] Project file `docs/product-research/concept/market-sizing.md`, version 0.1 (EXAMPLE): segment ranges, SOM sensitivity from USD 0.57 M to USD 2.29 M.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1 (EXAMPLE): pilot and production scenarios, sensitivity and economics.
- [S5] Texas Instruments, Neural-Network Processing Unit (NPU) Guide, SDAA185, February 2026, read 2026-12-14: CNNs and MLPs with ReLU are better supported than complex architectures such as LSTMs or transformers. https://www.ti.com/lit/an/sdaa185/sdaa185.pdf
- [S6] MLCommons, MLPerf Client page, retrieved 2026-12-13: v2.5 base models Qwen3 8B and Phi-4 Mini Instruct. https://mlcommons.org/benchmarks/client/
- [S7] Project file `docs/product-research/competition/scorecard.md` and `docs/product-research/competition/competitive-brief.md`, version 0.1 (EXAMPLE): weighted totals and positioning after S2.
- [S8] Hailo, Hailo-10H product page, read 2026-12-14: 40 TOPS INT4 and 20 TOPS INT8, 2.5 W typical, LPDDR4/4X memory. https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/

## Assumptions

- [A1] Method: simple payback on gross profit, ignoring cost of capital, price erosion and ramp; rounded to two significant digits.
- [A2] EXAMPLE: product life over which the NRE must be recovered, to be stated by the product manager.
- [A3] EXAMPLE: the team's own competitor notes in `docs/research/`; S2 replaces this with COMP- evidence.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | EXAMPLE: First draft from the template |
