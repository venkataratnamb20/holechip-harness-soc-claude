# Market requirements document: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

## Product vision

An M.2 2280 module that lets an edge box, an industrial PC or an installed PC run a 1 to 3B-parameter assistant and its camera analytics locally, offline and inside a fanless power budget, sold to OEMs and system integrators (IDEA-01, IDEA-02). It is a scaled-down first product against the LLM-capable modules on the market (Hailo-10H [S1], Axelera Metis [S2], DEEPX DX-M1 [S3]): half the compute of Hailo-10H, but a memory path sized for decode.

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Industrial PCs and edge AI boxes | IDEA-01 | Platform architect at an IPC or edge-box OEM; solution architect at a system integrator | Speed of a local assistant, camera analytics on the same module, fanless power, Linux support, module price, supply life |
| PCs without an integrated NPU | IDEA-02 | IT fleet manager or PC OEM business-line product manager | Assistant speed, fit in a free M.2 slot, driver support, price against a PC refresh |

## Use cases

- Operator or maintenance assistant answering questions about alarms, manuals and procedures, offline (WL-01, WL-02, WL-04, WL-05, WL-07).
- Summarising long documents such as shift logs and manuals (WL-08).
- Camera analytics in the same box: detection on one to four cameras and classification (WL-11, WL-13, WL-14).
- Assistant and camera analytics running at the same time (WL-17).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Run a 3B-class chat model offline at conversational speed on the module (target in WL-01) | Industrial PCs and edge AI boxes | Must | IDEA-01, WL-01, COMP-hailo-10h, [S4], [S5] |
| MR-002 | Start answering a chat turn within about a second and a half for a typical prompt (targets in WL-02 and WL-05) | All | Must | WL-02, WL-05, [S6] |
| MR-003 | Keep the answers and detections of quantised models close to the full-precision models (targets in WL-03, WL-06, WL-12, WL-15) | All | Must | WL-03, WL-06, WL-12, WL-15, [S7] |
| MR-004 | Run object detection on up to four cameras on the same module (targets in WL-11 and WL-13) | Industrial PCs and edge AI boxes | Must | IDEA-01, WL-11, WL-13, COMP-axelera-ai-metis, COMP-deepx-dx-m1 |
| MR-005 | Hold the whole model and its context on the module, without borrowing host memory (WL-08 sizes the context) | All | Must | WL-08, COMP-edgecortix-sakura-ii, COMP-nxp-ara240, [S5] |
| MR-006 | Fit a standard M.2 2280 M-key slot with a PCIe host link and run with passive cooling in a fanless box | All | Must | IDEA-01, COMP-hailo-10h, COMP-deepx-dx-m1, [S1], [S2], [S3] |
| MR-007 | Work with Linux hosts on x86-64 and Arm64 through a supported driver and runtime | All | Must | IDEA-01, [S8] |
| MR-008 | Run the assistant and camera analytics at the same time without the assistant stalling (target in WL-17) | Industrial PCs and edge AI boxes | Should | WL-17, IDEA-01 |
| MR-009 | Run a 1B-class model fast enough for simple assistants on many boxes (target in WL-04) | All | Should | WL-04, IDEA-01 |
| MR-010 | Import models from the frameworks buyers already use (PyTorch, ONNX) and run permissively licensed models | All | Should | [S1], WL-07, [S9] |
| MR-011 | Cost less per module than the LLM-capable modules on the market (USD 130 and up at retail [S10]) | All | Should | COMP-hailo-10h, COMP-memryx-mx3, COMP-deepx-dx-m1, [S10], [S3], [S11] |
| MR-012 | Deliver more assistant tokens and camera frames per watt than a host CPU fallback (targets in WL-10 and WL-16) | All | Should | WL-10, WL-16, [S10] |
| MR-013 | Operate over the ambient range of commercial edge boxes, -20 to 70 °C [S2] | Industrial PCs and edge AI boxes | Should | [S2], IDEA-01 |
| MR-014 | Boot only signed firmware, so field-deployed boxes cannot be reflashed with altered code | Industrial PCs and edge AI boxes | Should | COMP-nxp-ara240, [S12] |
| MR-015 | Add local AI to installed Linux desktops and thin clients through a free M.2 slot | PCs without an integrated NPU | Should | IDEA-02, [S13] |
| MR-016 | Operate over the industrial range of -40 to 85 °C [S1] | Industrial PCs and edge AI boxes | Could | [S1] |
| MR-017 | Report results in the task shapes of public benchmarks buyers already read (MLPerf Client, MLPerf Inference vision) | All | Could | WL-08, WL-09, WL-14, [S14] |
| MR-018 | Run models through an open runtime buyers already use (a llama.cpp or ONNX Runtime backend), not only through a vendor SDK | All | Should | COMP-hailo-10h, [S14], [S19] |

## Differentiators

Confirmed in S2 against `docs/product-research/competition/scorecard.md` and `competitive-brief.md` [S19]. The scorecard shows one lead for `OURS` (Cost); the other bullets rest on a lead over a named subset of competitors on the normalised MVP basis, or on an axis outside the scorecard, as each says. All rest on targets (`OURS` confidence Low) until the S4 performance model confirms them.

- **Price (scorecard lead: Cost, +1.0 over COMP-hailo-10h).** A list-equivalent USD 117 (the USD 90 volume ASP with a distributor margin [A4]) against USD 130 for the Hailo-10H HAT and USD 149 to USD 264 for COMP-memryx-mx3, COMP-deepx-dx-m1, COMP-edgecortix-sakura-ii and COMP-axelera-ai-metis [S19]. Marginal at one point; it holds only if the volume ASP holds.
- **3B decode per dollar (lead over the priced LLM modules, normalised MVP basis).** 6.8 tokens/s per USD 100 on Llama 3.2 3B (target WL-01) against 2.0 for COMP-hailo-10h, the only priced LLM module with a 3B measurement [S19]; COMP-nxp-ara240 publishes no price and is outside this comparison.
- **LLM decode within the 5 W class (lead over a named subset: COMP-hailo-10h, COMP-hailo-8, COMP-deepx-dx-m1, COMP-memryx-mx3).** OURS scores 4.0 on LLM performance against at most 2 in that subset, from a 34.1 GB/s memory path [S15][A1]; it trails COMP-nxp-ara240 (6.5 W, scaled 7B claim) and does not lead the scorecard overall [S19].
- **Openness of the engine (non-scorecard axis).** The Sky130 pilot publishes the RTL, golden model and bit-exact test vectors of the softmax, RMSNorm and SiLU units (WL-18) [A3]; no competitor in `competitors.md` publishes its engine [S19].

Dropped in S2: "LLM capability within a 3 W typical module" (the scorecard shows parity on energy efficiency, and COMP-hailo-10h claims 2.5 W typical [S1]).

Agreed by product-manager on 2026-12-14 from docs/product-research/competition/competitive-brief.md.

## MVP scope

The first product is a scaled-down version of the LLM-capable M.2 modules on the market. Later quality reviews judge each "scaled" spec value against this table; a value smaller than the reference without a row here is a gap.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak compute | Hailo-10H: 40 TOPS INT4, 20 TOPS INT8 [S1]; DX-M1: 25 TOPS [S3]; Metis: up to 214 TOPS [S2] | 20 TOPS INT4, 10 TOPS INT8 [A2] | Half of Hailo-10H; 40% of DX-M1 [S1][S3][A2] | Decode of 1-3B models is memory-bound [A1]; a smaller MAC array cuts die area, unit cost and NRE |
| Vision throughput | DX-M1: YOLOv8m at 133.6 frames/s at 640 x 640 [S16]; Metis: YOLOv8m at 235 frames/s [S17] | YOLO11m at 50 frames/s or more, four YOLO11s streams at 30 frames/s (WL-11, WL-13) [A2] | About a third of DX-M1 on a medium detector [S16][A2] | Follows from the compute scale; four cameras per box is the stated need (MR-004) |
| Memory capacity and type | Hailo-10H: 4 or 8 GB LPDDR4/4X [S1]; DX-M1: 4 GB LPDDR5 [S3] | 4 GB LPDDR4X [A2] | Kept at the lower reference option [S1][A2] | Holds a 3B model at 4-bit (2,435 MB [S5]) plus context (WL-08) |
| Memory bandwidth | SAKURA-II: up to 68 GB/s [S11]; Hailo-10H: not published [S1] | About 34.1 GB/s, 64-bit LPDDR4X at 4266 MT/s [S15][A1] | Not scaled; the decode lever [A2] | MR-001 sets it |
| Largest model | Ara240: Llama2-7B with up to 16 GB [S12]; SAKURA-II: 16 GB [S11] | 3B-class at 4-bit; Phi-4-mini (3.8B) as a stretch (WL-09) [A2] | Scaled to the brief's 1-3B range [A2] | 7-8B models need 8 to 16 GB and more power [S11][S12] |
| Host interface | PCIe Gen3 x4 on Hailo-10H, Metis and DX-M1 [S1][S2][S3] | PCIe Gen3 x4 [A2] | Kept [A2] | Standard M.2 M-key host link (MR-006) |
| Form factor | Hailo-10H: M.2 2242 and 2280 [S1]; Metis and DX-M1: M.2 2280 [S2][S3] | M.2 2280 M-key [A2] | 2242 variant removed [A2] | Two DRAM packages and a heatsink need the 80 mm length [A2] |
| Module power | Hailo-10H: 2.5 W typical [S1]; DX-M1: 2 to 5 W [S3]; Metis: 10 W TDP [S2] | At most 3 W typical, 5 W maximum [A2] | Same class as DX-M1 [S3][A2] | Passive cooling (MR-006) |
| Operating temperature | Hailo-10H: -40 to 85 °C [S1]; Metis: -20 to 70 °C [S2] | -20 to 70 °C ambient [A2] | Narrowed to the Metis standard range; industrial range is a later SKU (MR-016) [S2][A2] | Qualification cost of the first product |
| Host software | Hailo-10H: Linux, Windows and Android hosts [S1] | Linux on x86-64 and Arm64 [A2] | Windows and Android removed from the MVP [A2] | Driver and runtime effort (MR-007) |
| Transformer operations | Not documented for the references [S1][S2][S3] | Softmax, RMSNorm, rotary embedding and SiLU in hardware [A2] | Kept at full function [A2] | No layer may fall back to the host |
| Pilot silicon | Not applicable to the references | MAC slice with softmax, RMSNorm and SiLU units on Sky130 TTSKY27a tiles, bit-exact (WL-18) [S18][A3] | Function only, no production speed [A3] | Fits the open-shuttle budget and the 8x2 tile area |

## Constraints

- The Sky130 pilot proves the engine bit-exact on a tiny model (WL-18); it meets none of the production needs above, and pilot chips are not sold.
- The production die needs a 16nm/12nm FinFET node, PCIe Gen3 x4 and 64-bit LPDDR4X IP on the deferred commercial track; its NRE is an estimate (business case, RISK-007).
- The production track depends on design-win volume; the business case sets the condition.

## Out of scope

- Training and fine-tuning on the module; datacenter serving; models above the 3B class except the Phi-4-mini stretch row (WL-09).
- Speech recognition and translation (IDEA-07 parked), vision-language models (a follow-on after S4).
- Windows and Android hosts, the M.2 2242 form factor and the -40 to 85 °C range in the MVP (MR-016 is a later SKU).

## Questions for S2

Answered in S2 from `competitors.md`, `benchmarks.md` and the scorecard [S19]:

- Memory bandwidth: only COMP-edgecortix-sakura-ii publishes one (up to 68 GB/s); Hailo-10H, DX-M1, Ara240 and Metis M.2 Max do not. Published LLM rates exist only for COMP-hailo-10h (claim over 10 tokens/s on 2B models; 2.60 tokens/s measured on Llama 3.2 3B) and COMP-nxp-ara240 (14 tokens/s on Llama2-7B, a claim that exceeds a 64-bit LPDDR4 ceiling).
- Volume prices: none published; single-unit prices range from USD 130 to about USD 264. Still open: OEM volume quotes (carried to S3 as an assumption, RISK-007).
- Hardware softmax and normalisation: no competitor documents them on the pages read. Still open.
- Hosts: COMP-hailo-10h supports Linux, Windows and Android on x86 or Arm; COMP-deepx-dx-m1 Windows and Ubuntu; COMP-nxp-ara240 Linux. Linux-only is a gap for the PC segment (MR-015), accepted for the MVP.
- Industrial temperature range: Hailo-10H offers -40 to 85 °C and Metis -20 to 70 °C as standard; OEM demand for the first product is still open (MR-016 stays Could).

## Sources

- [S1] Hailo, Hailo-10H M.2 module page, read 2026-12-14: 40 TOPS INT4, 20 TOPS INT8, 2.5 W typical, 4 or 8 GB LPDDR4/4X, PCIe Gen3 x4, M.2 Key M 2242 and 2280, -40 to 85 °C, Linux, Windows and Android hosts; TensorFlow, TensorFlow Lite, Keras, PyTorch and ONNX. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S2] Axelera AI, Metis M.2 datasheet issue 9, 2025-07-25, read 2026-12-14: up to 214 TOPS, 1 GB LPDDR4X, PCIe Gen3 x4, M.2 2280 M-key, TDP 10 W, -20 to 70 °C. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S3] DigiKey, DEEPX DX-M1 M.2 module product highlight, read 2026-12-14: 25 TOPS, 4 GB LPDDR5, PCIe Gen3 x4, M.2 2280 M-key, 1 W to 5 W (2 W to 5 W in the summary), USD 180. https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module
- [S4] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: Hailo-10H measured 2.60 tokens/s on Llama3.2 3B and 6.74 tokens/s on Qwen 2.5 instruct 1.5B. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S5] Meta, Llama 3.2 1B model card, read 2026-12-14: 1.23B and 3.21B parameters; 4-bit SpinQuant files of 1,083 MB and 2,435 MB. https://huggingface.co/meta-llama/Llama-3.2-1B
- [S6] Hailo, Hailo-10H general availability press release, 2025-07-22, read 2026-12-14: first-token latency under 1 second and over 10 tokens/s on 2B models. https://hailo.ai/?p=26236
- [S7] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU 63.4 in BF16 against 62 (SpinQuant) and 62.4 (QLoRA) for the 3B model. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S8] IDC, China industrial computer market press release, 2025-06-19, read 2026-12-14: x86 holds over 80% of the market; Arm and RISC-V discussed as growing. https://www.idc.com/resource-center/press-releases/idc-industry-transformation-shapes-market-opportunities-chinas-industrial-computer-market-stabilizes-and-rebounds/
- [S9] Qwen, Qwen3-1.7B model card, read 2026-12-14: Apache-2.0 licence. https://huggingface.co/Qwen/Qwen3-1.7B
- [S10] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: the HAT with Hailo-10H and 8 GB sells for USD 130; DeepSeek R1 1.5B on the Pi 5 with the HAT drew 7.2 to 7.6 W against 10.2 to 10.6 W on a CM5 running the model on its CPU. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S11] EdgeCortix, SAKURA-II modules and cards page, read 2026-12-14: 60 TOPS INT8, 16 GB LPDDR4 at up to 68 GB/s, 10 W typical; 8 GB module USD 249. https://edgecortix.com/en/products/sakura-modules-and-cards
- [S12] NXP, Ara240 DNPU fact sheet, read 2026-12-14: up to 40 eTOPS, up to 16 GB LPDDR4, 6.5 W typical, Llama2-7B at 14 output tokens/s, secure boot and a root-of-trust processor. https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S13] Gartner, AI PC press release, 2025-08-28, read 2026-12-14: AI PCs 54.7% of 2026 PC shipments. https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025
- [S14] MLCommons, MLPerf Client page, read 2026-12-14: version 2.5, TTFT and tokens-per-second metrics, task categories with input and output lengths. https://mlcommons.org/benchmarks/client/
- [S15] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin; x32 per die. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S16] DEEPX, AI Accelerator Products brochure, 2025-04-11, read 2026-12-14: DX-M1 YOLOv8m at 133.60 frames/s at 640 x 640 with 2.76 W NPU power. https://deepx.ai/wp-content/uploads/2025/04/11164950/DEEPX-AI-Accelerator-Products-E-Brochure_2025-0411.pdf
- [S17] Axelera AI, Metis AIPU benchmarks page, competitor data as of August 2026, read 2026-12-14: YOLOv8m at 235 frames/s inference-only at 640 x 640. https://axelera.ai/metis-aipu-benchmarks
- [S19] Project files `docs/product-research/competition/competitors.md`, `benchmarks.md`, `scorecard.md` and `competitive-brief.md`, version 0.1, 2026-12-14: seven M.2-module competitors, Cost lead +1.0 over COMP-hailo-10h, 6.8 against 2.0 3B decode tokens/s per USD 100, LLM performance 4.0 against at most 2 in the 5 W subset, prices USD 130 to about USD 264.
- [S18] Tiny Tapeout, shuttle runs page, read 2026-12-14: TTSKY27a planned with a May 2027 deadline. https://www.tinytapeout.com/runs

## Assumptions

- [A1] Arithmetic: 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s; reading the whole 4-bit model per token, 34.1 ÷ 2.435 ≈ 14 tokens/s for Llama 3.2 3B. Real decode reaches a fraction of this bound.
- [A2] MVP scale and targets chosen by the product manager (the example's product owner), declared in `docs/product-research/concept/ideation.md` and costed in `nre-cost-model.md` (module ASP USD 90).
- [A3] The team publishes the pilot's RTL, golden model and test vectors with its Tiny Tapeout design.
- [A4] List-equivalent price = USD 90 volume ASP × 1.3 distributor margin = USD 117 (scorecard assumption A6).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 17 market requirements, four hypothesis differentiators, MVP scope against Hailo-10H, Metis and DX-M1 |
| 0.2 | 2026-12-14 | product-manager | S2 refinement: differentiators confirmed or replaced from the scorecard (one scorecard lead, two subset leads, one non-scorecard axis); COMP- evidence added; MR-018 added; questions for S2 answered |
| 0.3 | 2026-12-14 | product-manager | Pre-gate review: evidence tags added to MR-011, MR-013, MR-016 and two MVP-scope cells |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
