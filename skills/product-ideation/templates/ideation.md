# Product ideation: EXAMPLE product name

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-IDEATION | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** EXAMPLE `as_of` from `npu-state show --json`; every source is dated on or before it

<!-- Template from the product-ideation skill. Every line and row marked EXAMPLE
illustrates the format only: replace or delete it. Every number outside the Idea
table carries an [S#] tag (listed under Sources) or an [A#] tag (listed under
Assumptions). The Idea table header must not change (contract §4). -->

## Problem framing

<!-- Who has the pain, what they do today, why that falls short, why silicon fixes it. -->

EXAMPLE: Laptop makers want private, offline assistants, and AI PCs are forecast to reach 143 million shipments in 2026 [S1]. Decode on an 8B-class model is memory-bound: at 4-bit weights each generated token reads about 4 GB of weights [A1], so integrated NPUs sharing laptop memory with the CPU and GPU cannot hold conversational speed within the battery budget. A dedicated engine with its own memory path and hardware softmax and norm units removes the host fallback.

## Jobs to be done

- EXAMPLE (end user): When I am offline on a flight, I want to summarise and draft documents with a local assistant, so I can work without sending data to the cloud.
- EXAMPLE (laptop OEM): When I plan next year's laptop, I want an add-in NPU that runs 8B-class models [A1] inside the battery budget, so I can ship AI features without a discrete GPU.
- EXAMPLE (SoC licensee): When I build a voice-controlled appliance chip, I want a small transformer-capable NPU block, so I can add speech commands without a cloud link.

## Constraints

- EXAMPLE: Profile `client`, chosen at `/npu:init`. The production chip waits for the deferred commercial track; the pilot goes on Sky130 (the default PDK) through Tiny Tapeout, whose next Sky130 run, TTSKY27a, has a May 2027 deadline [S2].
- EXAMPLE: Pilot budget cap of USD 300 K, people included [A2].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the anchored rubric of the product-ideation skill [A3]. A weak criterion sinks the total, which is the intent.

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness; `Drop` the rest [A3].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | EXAMPLE: M.2 LLM accelerator module for laptops | 8B-class chat decode is memory-bound on integrated NPUs | Laptop OEMs | 5 | 3 | 4 | 60 | Pursue |
| IDEA-02 | EXAMPLE: Low-power speech-recognition NPU IP for earbuds and appliances | Cloud speech recognition adds latency and privacy risk | Consumer-device SoC licensees | 4 | 4 | 3 | 48 | Park |
| IDEA-03 | EXAMPLE: Offline translation companion chip for handheld translators | Speech translation needs a network link today | Handheld translator makers | 3 | 3 | 3 | 27 | Drop |
| IDEA-04 | EXAMPLE: Embedded NLP intent engine for industrial operator panels | Keyword spotting cannot parse free-form commands | Industrial HMI OEMs | 3 | 4 | 2 | 24 | Drop |
| IDEA-05 | EXAMPLE: Transformer NPU IP with hardware softmax and norms for client SoCs (on-device LLM) | Non-GEMM ops fall back to a DSP or the host CPU | Client SoC vendors | 4 | 3 | 4 | 48 | Pursue |
| IDEA-06 | EXAMPLE: Datacenter LLM inference card | Serving cost per token in the cloud | Cloud providers | 5 | 1 | 2 | 10 | Drop |

## Score rationale

- IDEA-01 (EXAMPLE): Value 5 because the AI PC base is large and growing [S1]; Feasibility 3 because the production part needs an LPDDR interface and a commercial node, while the pilot can only prove the engine [S2]; Differentiation 4 from hardware non-GEMM ops, the gap the competitor notes in `docs/research/` point to [A4].
- IDEA-05 (EXAMPLE): Same engine as IDEA-01 sold as IP; ties with IDEA-02 on score and wins on synergy, since one architecture serves both [A3].
- IDEA-02 (EXAMPLE, Park): Strong feasibility, but speech-only NPUs are crowded [A4]. Revisit if S2 finds no transformer-capable speech IP below the power target.

## Decision

EXAMPLE: Pursue IDEA-01 (production module) and IDEA-05 (IP form of the same engine); park IDEA-02. Next: `market-sizing` sizes the laptop-module and client-SoC-IP segments; `nlp-workload-catalogue` lists 8B-class [A1] chat, summarisation and speech workloads; `mrd-writer` cites IDEA-01 and IDEA-05 as evidence; `business-case` uses the problem framing above.

## MVP scope

EXAMPLE: IDEA-01 is a scaled-down first product. Market references: Hailo-10H [S3]; S2 adds the others as COMP- rows.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| EXAMPLE: Peak compute | Hailo-10H: 20 TOPS INT8, 40 TOPS INT4 [S3] | 5 TOPS INT8 [A5] | A quarter of the reference [A5] | First product within budget; decode is memory-bound anyway [A1][A5] |
| EXAMPLE: Typical power | Hailo-10H: 2.5 W typical [S3] | 2.5 W typical [A5] | Kept [A5] | The laptop M.2 thermal budget is the buyer's constraint [A5] |
| EXAMPLE: Numerics | Hailo-10H: INT4 and INT8 [S3] | INT4 weights, INT8 activations [A1] | Kept [A1] | Needed for 8B-class decode [A1] |
| EXAMPLE: Memory | Hailo-10H: LPDDR4/4X [S3] | LPDDR4X, one channel [A5] | Same type, narrower [A5] | Cost and pin count of the first module [A5] |

## Sources

- [S1] Gartner, "Gartner Says AI PCs Will Represent 31% of Worldwide PC Market by the End of 2025", press release, 2025-08-28: 143 million AI PCs forecast for 2026. https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025
- [S2] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTSKY27a (Sky130) planned with a May 2027 deadline and shipping estimated November 2027; dates are estimates. https://www.tinytapeout.com/runs
- [S3] Hailo, Hailo-10H product page, read 2026-12-14: 40 TOPS INT4 and 20 TOPS INT8, 2.5 W typical, LPDDR4/4X memory. https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/

## Assumptions

- [A1] Arithmetic, not a measurement: 8 billion parameters × 4 bits ÷ 8 bits per byte; ignores KV-cache and activation traffic.
- [A2] EXAMPLE: pilot budget cap set by the sponsor; replace with the real figure.
- [A3] Scoring method of this file: product of three 1–5 ratings, decision rule as stated under Scoring.
- [A4] EXAMPLE judgement from the competitor notes; S2 replaces it with COMP- evidence.
- [A5] EXAMPLE: MVP scale chosen by the product manager: a quarter of the reference compute in the same power class and memory type, to fit the first product's budget.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | EXAMPLE: First draft from the template |
