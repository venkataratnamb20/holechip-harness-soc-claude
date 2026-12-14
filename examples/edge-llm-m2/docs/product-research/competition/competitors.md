# Competitors: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-COMPETITORS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: edge-llm-m2 · Segment: M.2 AI accelerator modules for industrial PCs, edge boxes and PCs (MRD segments) · As of: 2026-12-14

## Method

- One row per accelerator chip in the segment, described as sold on its M.2 module; module variants of the same chip share the chip's row (Axelera Metis M.2 and M.2 Max).
- Numbers are copied as the source states them, in normalised units: TOPS (dense, at the precision named first in Precision), W, GB, GB/s. Unknown values are `n/a`, never blank and never guessed.
- Power (W) carries its basis after the number: `typ`, `max`, `TDP` or `board`.
- A value that the source does not state but that is derived from it carries an `[A#]` tag that names the formula.
- Confidence: `High` = vendor datasheet that states the conditions, or an MLPerf-audited result; `Medium` = vendor page, brief or press release without full conditions; `Low` = third-party report, estimate, pre-silicon or unresolved conflict.
- Search: the three market references named for this class (Hailo-10H, Axelera Metis, DEEPX DX-M1), the other edge accelerators sold as M.2 modules found by search (NXP Ara240, EdgeCortix SAKURA-II, MemryX MX3) and Hailo's vision-only predecessor (Hailo-8).

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-hailo-10h | Hailo | Hailo-10H (M.2 module) | Edge accelerator, LLM-capable M.2 module | n/a | 20 | INT8; INT4 (40) | 2.5 typ | 8.0 [A1] | LPDDR4/4X, 4 or 8 GB on the module; bandwidth n/a | PCIe Gen3 x4; M.2 Key M 2242 and 2280 | TensorFlow, TensorFlow Lite, Keras, PyTorch, ONNX; Linux, Windows and Android hosts on x86 or Arm | [S1], [S2], [S3] | Medium |
| COMP-hailo-8 | Hailo | Hailo-8 (M.2 module) | Edge vision accelerator, M.2 module | n/a | 26 | INT8 | 2.5 typ | 10.4 [A2] | On-die memory only; no external DRAM | PCIe Gen3 x4 (Key M) or x2 (Key B+M); M.2 Key M, B+M and A+E | TensorFlow, TensorFlow Lite, ONNX, Keras, PyTorch | [S4], [S5] | Medium |
| COMP-axelera-ai-metis | Axelera AI | Metis (M.2 and M.2 Max modules) | Edge vision accelerator; M.2 Max aimed at LLMs and VLMs | 12 nm, foundry not stated | 214 | n/a | 10 TDP | 21.4 [A3] | LPDDR4X 1 GB (M.2); up to 16 GB (M.2 Max); bandwidth n/a | PCIe Gen3 x4; M.2 2280 M-key | Voyager SDK | [S6], [S7], [S8], [S9] | Medium |
| COMP-deepx-dx-m1 | DEEPX | DX-M1 (M.2 module) | Edge vision accelerator, M.2 module | n/a | 25 | INT8 | 5 max | 5.0 [A4] | LPDDR5 4 GB on the module (2 x 2 GB); 1 Gbit NAND | PCIe Gen3 x4 (x1 compatible); M.2 2280 M-key | PyTorch, ONNX, TensorFlow, TensorFlow Lite, Keras; Windows 10 and 11, Ubuntu 20.04 and 22.04 | [S10], [S11], [S12] | Medium |
| COMP-nxp-ara240 | NXP | Ara240 (Ara-2, M.2 module) | Edge accelerator, LLM-capable | n/a | n/a | not stated; vendor quotes 40 eTOPS | 6.5 typ | n/a | LPDDR4 up to 16 GB; bandwidth n/a | PCIe Gen4 x4; USB 3.2 Gen 1; M.2 Key M module | TensorFlow, PyTorch, ONNX; Linux runtime | [S13] | Medium |
| COMP-edgecortix-sakura-ii | EdgeCortix | SAKURA-II (M.2 module) | Edge accelerator, LLM-capable M.2 module | n/a | 60 | INT8; BF16 (30) | 10 typ | 6.0 [A5] | LPDDR4 16 GB (2 x 8 GB) at up to 68 GB/s; 8 GB option | PCIe Gen3 x4; M.2 2280 Key M | n/a | [S14] | Medium |
| COMP-memryx-mx3 | MemryX | MX3 (four-chip M.2 module) | Edge vision accelerator, M.2 module | n/a | 24 | n/a; weights INT4, INT8 or INT16, BF16 | 8 board | 3.0 [A6] | No DRAM; up to 42 million 8-bit parameters on the four chips | PCIe Gen3 M.2 2280 slot; lanes n/a | TensorFlow, ONNX | [S15] | Low |

## Prices seen (single unit, retail or distributor)

| Product | Price | Note | Source |
| --- | --- | --- | --- |
| COMP-hailo-10h | USD 130 | Raspberry Pi AI HAT+ 2 with Hailo-10H and 8 GB, a HAT rather than the M.2 module | [S3] |
| COMP-deepx-dx-m1 | USD 180 | DigiKey, part DX-M1BNM5604 | [S10] |
| COMP-memryx-mx3 | USD 149 | Launch price | [S15] |
| COMP-edgecortix-sakura-ii | USD 249 | 8 GB M.2 module, direct from EdgeCortix | [S14] |
| COMP-axelera-ai-metis | EUR 229.95 | Metis M.2, as reported by CNX Software | [S9] |

## Gaps and conflicts

- COMP-hailo-10h: process node and memory bus width are not stated [S1][S2]; the 2.5 W is "typical" with no workload [S1]. Hailo's own LLM claim (over 10 tokens/s on 2B models) and a third-party measurement (2.60 tokens/s on Llama 3.2 3B) disagree in scale; they are on different models, so both go to `benchmarks.md` [S3][S16].
- COMP-hailo-8: the module page states no power; the 2.5 W typical comes from the chip page [S4][S5].
- COMP-axelera-ai-metis: the datasheet states "up to 214 TOPS" without a precision [S6], so lint warns and Confidence stays Medium; the 12 nm node comes from a third-party article [S8]. Power basis: 10 W TDP, typical 3.5 to 9 W at 25 °C [S6]. The M.2 Max adds up to 16 GB and claims double the memory bandwidth of the M.2, with a typical average of 6.5 W, but publishes no bandwidth or tokens/s figure [S7]. TOPS/W from TDP [A3].
- COMP-deepx-dx-m1: power conflict on the lower bound only: DigiKey's text says 1 W to 5 W and its summary 2 W to 5 W [S10]; DFRobot says 2 W to 5 W [S11]; DEEPX's brochure says 3 W to 5 W for the M.2 and "under 5W" for the chip [S12]. All agree on 5 W at most, so the row uses `5 max` and keeps Medium. DEEPX also quotes "200 eTOPS" [S12], not used.
- COMP-nxp-ara240: the product was Kinara's Ara-2 before NXP acquired Kinara; NXP is the current owner [S13]. The fact sheet defines eTOPS only as "equivalent TOPS", so Peak TOPS and TOPS/W stay `n/a` [S13]; precision, process and memory bus width are not stated.
- COMP-edgecortix-sakura-ii: software stack not read on the page fetched [S14]; power "varies depending on the model, frequency and duty cycle" beyond the 10 W typical [S14].
- COMP-memryx-mx3: only a press report was read (Low); it states 6 TOPS per chip, 24 TOPS per module and 6 to 8 W, without a precision for the TOPS figure [S15]. The row uses the 8 W upper end as board power.
- Undated sources: the vendor product pages and fact sheets [S1][S2][S4][S5][S11][S13][S14] and the TechInsights article [S8] carry no publication date; they were read on 2026-12-14 and describe products already shipping, so they fall inside the as-of date; a dated datasheet replaces each at the next refresh.
- Left out: SiMa.ai Modalix (50 TOPS, under 10 W, PCIe Gen5 x8) is sold as a chip package, with no M.2 module on its product brief (Rev. 2026.6) [S17]; Google Coral M.2 (Edge TPU) was not fetched in this round (its product page redirected), so it is not listed; integrated client NPUs (Intel, AMD, Qualcomm) are not M.2 add-ins and are covered through the non-AI-PC segment definition in market sizing.

## Sources

- [S1] Hailo, "Hailo-10H M.2 AI Acceleration Module" product page, undated, https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/ (accessed 2026-12-14)
- [S2] Hailo, "Hailo-10H AI accelerator" product page (2.5 W typical, LPDDR4/4X, industrial -40 to 85 °C and automotive -40 to 105 °C), undated, https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ (accessed 2026-12-14)
- [S3] CNX Software, "Raspberry Pi AI HAT+ 2 review: a 40 TOPS AI accelerator tested with computer vision, LLM and VLM workloads", 2026-01-20, https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/ (accessed 2026-12-14)
- [S4] Hailo, "Hailo-8 M.2 AI acceleration module" product page, undated, https://hailo.ai/products/ai-accelerators/hailo-8-m2-ai-acceleration-module/ (accessed 2026-12-14)
- [S5] Hailo, "Hailo-8 AI accelerator" product page (26 TOPS, 2.5 W typical, no external memory), undated, https://hailo.ai/products/ai-accelerators/hailo-8-ai-accelerator/ (accessed 2026-12-14)
- [S6] Axelera AI, "Metis M.2 datasheet", AX-000542-DS-9, issue 9, 2025-07-25, https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf (accessed 2026-12-14)
- [S7] Axelera AI, "Axelera AI boosts LLMs at the edge by 2x with Metis M.2 Max introduction", 2025-09-08, https://axelera.ai/news/axelera-ai-boosts-llms-at-the-edge-by-2x-with-metis-m.2-max-introduction (accessed 2026-12-14)
- [S8] TechInsights, "Axelera offers 210 TOPS for the edge" (12 nm die), undated, https://www.techinsights.com/blog/axelera-offers-210-tops-edge (accessed 2026-12-14)
- [S9] CNX Software, "Axelera Metis M.2 Max Edge AI module doubles LLM and VLM processing speed", 2025-09-09 (Metis M.2 listed at EUR 229.95), https://www.cnx-software.com/2025/09/09/axelera-metis-m-2-max-edge-ai-module-doubles-llm-and-vlm-processing-speed/ (accessed 2026-12-14)
- [S10] DigiKey, "DX-M1 M.2 AI Acceleration Module" product highlight, 2025-10-17, https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module (accessed 2026-12-14)
- [S11] DFRobot, "DX-M1 AI Accelerator" wiki (SKU DFR1252), undated, https://wiki.dfrobot.com/SKU_DFR1252_DX-M1%20AI%20Accelerator (accessed 2026-12-14)
- [S12] DEEPX, "AI Accelerator Products" brochure, 2025-04-11, https://deepx.ai/wp-content/uploads/2025/04/11164950/DEEPX-AI-Accelerator-Products-E-Brochure_2025-0411.pdf (accessed 2026-12-14)
- [S13] NXP, "Ara240 discrete NPU" fact sheet, undated, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-14)
- [S14] EdgeCortix, "SAKURA-II modules and cards" page, undated, https://edgecortix.com/en/products/sakura-modules-and-cards (accessed 2026-12-14)
- [S15] Tom's Hardware, "MemryX launches USD 149 MX3 AI Accelerator Module capable of 24 TOPS", 2024-12-20, https://www.tomshardware.com/tech-industry/artificial-intelligence/memryx-launches-usd149-mx3-m-2-ai-accelerator-module-capable-of-24-tops-compute-power (accessed 2026-12-14)
- [S16] Hailo, "Hailo Announces General Availability of Hailo-10H Edge AI Accelerator with Generative AI Capabilities", press release, 2025-07-22, https://hailo.ai/?p=26236 (accessed 2026-12-14)
- [S17] SiMa.ai, "Modalix MLSoC Product Brief", Rev. 2026.6, https://sima.ai/wp-content/uploads/2026/06/Modalix-MLSoC-Product-Brief_v1.3.pdf (accessed 2026-12-14)

## Assumptions

- [A1] TOPS/W = 20 INT8 TOPS ÷ 2.5 W typical [S1]; optimistic, because peak compute and typical power are not measured together.
- [A2] TOPS/W = 26 TOPS ÷ 2.5 W typical [S5]; same caveat as [A1].
- [A3] TOPS/W = 214 TOPS ÷ 10 W TDP [S6]; the precision of the TOPS figure is not stated.
- [A4] TOPS/W = 25 INT8 TOPS ÷ 5 W maximum [S10]; a lower bound, since typical power is below 5 W.
- [A5] TOPS/W = 60 INT8 TOPS ÷ 10 W typical [S14]; same caveat as [A1].
- [A6] TOPS/W = 24 TOPS ÷ 8 W, the upper end of the 6 to 8 W module range [S15].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: seven M.2-module competitors, prices seen, gaps and conflicts |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
