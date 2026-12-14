# Market requirements document: EXAMPLE product name

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-MRD | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** EXAMPLE `as_of` from `npu-state show --json`; every source is dated on or before it

<!-- Template from the mrd-writer skill. Lines and rows marked EXAMPLE show the format
only: replace or delete them. The MRD table header must not change (contract §4).
Evidence cells hold an [S#] tag, a COMP-, WL- or IDEA- ID; never empty. Every number
carries an [S#] or [A#] tag. Replace {{DOC_PREFIX}} with the prefix in CLAUDE.md.
After G1 the gate approves it and this file is frozen. -->

## Product vision

EXAMPLE: A transformer engine that lets laptops and client devices run 8B-class assistants [S1], speech and translation offline, sold as an M.2 module (IDEA-01) and as NPU IP (IDEA-05).

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| EXAMPLE: AI PC module | IDEA-01 | Laptop OEM platform architect | Speed on chat workloads, battery impact, driver support, module cost |
| EXAMPLE: Client SoC IP | IDEA-05 | SoC architect at a client chip vendor | Area and power per workload, bus integration, software stack, licence terms |

## Use cases

- EXAMPLE: Offline chat and drafting (WL-01, WL-04).
- EXAMPLE: Summarising long documents (WL-02, WL-03).
- EXAMPLE: Live captions and translation (WL-06, WL-08).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | EXAMPLE: Run 8B-class chat models offline at conversational speed on a laptop | AI PC module | Must | IDEA-01, WL-01, [S1] |
| MR-002 | EXAMPLE: Start answering a long-document summary request within about a second | AI PC module | Must | WL-02, [S1] |
| MR-003 | EXAMPLE: Keep quality close to the full-precision model after quantisation | All | Must | WL-03, [S1] |
| MR-004 | EXAMPLE: Stay inside the battery budget of a thin laptop during sustained chat | AI PC module | Must | WL-05, IDEA-01 |
| MR-005 | EXAMPLE: Plug into an M.2 slot and work with the main client AI runtimes | AI PC module | Should | IDEA-01, [S2] |
| MR-006 | EXAMPLE: Produce live captions faster than real time on device | Client SoC IP | Should | WL-06, IDEA-05 |
| MR-007 | EXAMPLE: Integrate as synthesisable IP on a standard on-chip bus | Client SoC IP | Should | IDEA-05 |
| MR-008 | EXAMPLE: Translate sentences offline in conversation | Client SoC IP | Could | WL-08 |
| MR-009 | EXAMPLE: Report results on public benchmarks buyers already use | All | Should | WL-02, WL-04, [S1], [S2] |

## Differentiators

- EXAMPLE (hypothesis, S2 confirms with COMP- evidence): Softmax, normalisation and activation run in hardware, so no transformer operation falls back to a DSP or the host CPU (IDEA-05) [S3].
- EXAMPLE (hypothesis): Published tokens per joule on the catalogue workloads with the full setup disclosed, instead of peak TOPS (WL-05).
- EXAMPLE (hypothesis): One engine sold as a module and as IP, de-risked by an open-PDK pilot tile whose RTL and test vectors are published (IDEA-01, IDEA-05) [A1].

## MVP scope

EXAMPLE: The first product is a scaled-down pilot of the AI PC module (IDEA-01). Later quality reviews judge each "scaled" spec value against this table.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| EXAMPLE: Peak compute | Hailo-10H: 20 TOPS INT8 [S4] | One small array on a 3x2 Tiny Tapeout tile [A2] | Far below the reference; proves bit-exact function only [A2] | An open-shuttle pilot fits the NRE and schedule; scale comes with the commercial node [A2] |
| EXAMPLE: Model size | 8B-class chat [S1] | Tiny model of WL-09 [A2] | Reduced to a test model [A2] | Weights must fit on-chip SRAM of the pilot tile [A2] |
| EXAMPLE: Memory | Hailo-10H: LPDDR4/4X [S4] | No external DRAM; weights streamed over SPI [A2] | Removed [A2] | Pilot pads and area cannot carry a DRAM interface [A2] |
| EXAMPLE: Transformer operations | Softmax and normalisation in hardware (differentiator) [S3] | Kept [A2] | Kept at full function [A2] | The differentiator must be proven on silicon [A2] |

## Constraints

- EXAMPLE: The pilot tile on an open PDK proves the engine bit-exact on a tiny model (WL-09); it does not meet the production needs above.
- EXAMPLE: Production needs a commercial node and interface IP on the deferred commercial track.

## Out of scope

- EXAMPLE: Training; datacenter serving; models far beyond the 8B class [S1].

## Questions for S2

- EXAMPLE: Which competitors document hardware non-GEMM units, and at what measured efficiency?
- EXAMPLE: Which client runtimes do module competitors support today?

## Sources

- [S1] MLCommons, MLPerf Inference rules, Edge benchmark table, read 2026-12-13: summarisation on Llama3.1-8B with a quality target of 99% of FP32 ROUGE. https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
- [S2] MLCommons, MLPerf Client page, retrieved 2026-12-13: v2.5 base models, TTFT and tokens-per-second metrics, and the client runtimes it supports. https://mlcommons.org/benchmarks/client/
- [S3] Texas Instruments, Neural-Network Processing Unit (NPU) Guide, SDAA185, February 2026, read 2026-12-14: CNNs and MLPs with ReLU are better supported than complex architectures such as LSTMs or transformers. https://www.ti.com/lit/an/sdaa185/sdaa185.pdf
- [S4] Hailo, Hailo-10H product page, read 2026-12-14: 40 TOPS INT4 and 20 TOPS INT8, 2.5 W typical, LPDDR4/4X memory. https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/

## Assumptions

- [A1] EXAMPLE: the team chooses to publish the pilot RTL and test vectors.
- [A2] EXAMPLE: MVP scale chosen for an open-shuttle pilot; the scale and the reasons are the team's decision, recorded here for the quality review.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | EXAMPLE: First draft from the template |
