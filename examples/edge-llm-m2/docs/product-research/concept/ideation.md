# Product ideation: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-IDEATION | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (`as_of` from `npu-state show --json`); every source below is dated on or before it.

**Brief.** A scaled-down M.2 2280 AI accelerator module that runs small language models (about 1 to 3 B parameters, quantised) and vision models locally in edge boxes, industrial PCs and laptops, attached over PCIe. The company sells modules to OEMs and system integrators. It must be a minimum viable product, a scaled-down version of what is on the market.

## Problem framing

- **Who has the pain.** The buyer is the OEM or system integrator that builds edge boxes, industrial PCs (IPCs) and business PCs; the end user is the operator, technician or office worker who wants an assistant that answers without a cloud link, next to the camera analytics the box already runs. IPC volume is large and growing: China alone shipped 3.69 million industrial computers in 2024 and IDC forecasts 6.93 million by 2029 [S2].
- **What they do today.** Vision-only M.2 accelerators carry no DRAM and hold only small CNN weights: MemryX MX3 holds up to 42 million 8-bit parameters across four chips [S8], and Hailo-8 has no external memory interface [S15]. A 3B-class model needs gigabytes of weights (2,435 MB for Llama 3.2 3B at 4-bit [S10]), so these boxes fall back to the host CPU, a discrete GPU or the cloud.
- **Why that falls short.** The buyer metrics are decode speed (tokens/s), time to first token, module power inside a fanless slot, and module price. The first LLM-capable M.2 modules are new and slow on 3B models: a Hailo-10H measured 2.60 tokens/s on Llama 3.2 3B and 6.74 tokens/s on Qwen 2.5 1.5B in a January 2026 review [S5], against Hailo's own claim of more than 10 tokens/s on 2B models [S4].
- **Why silicon.** Decode is memory-bound: every generated token reads the whole weight set, so speed is set by DRAM bandwidth, not by peak TOPS. A 64-bit LPDDR4X interface at 4266 MT/s [S13] gives about 34.1 GB/s [A1], an upper bound of about 14 tokens/s for a 3B model at 4-bit and about 31 tokens/s for a 1B model [S10][A1]. A dedicated engine with its own wide DRAM path and hardware softmax, normalisation and activation units does this inside a few watts; a host CPU sharing system memory cannot.
- **Why now.** Quantised 1 to 3B models designed for devices exist with published accuracy (Llama 3.2 1B and 3B, released 2024-09-25, with 4-bit SpinQuant and QLoRA variants [S10]); LLM-capable M.2 modules appeared only in 2025 (Hailo-10H general availability on 2025-07-22 [S4]); and a Sky130 Tiny Tapeout pilot (TTSKY27a, deadline May 2027 [S9]) makes a silicon proof of the engine affordable.

## Jobs to be done

- **IPC or edge-box OEM (buyer).** When I design next year's edge box, I want one M.2 module that runs both the camera analytics and a small local assistant, so I can ship one SKU without a GPU inside a fanless power budget.
- **System integrator (buyer).** When I deploy a maintenance assistant on a factory floor with no cloud link, I want a 1 to 3B model to start answering within about a second, so operators accept it in daily use.
- **Machine operator (end user).** When an alarm code appears on the HMI, I want to ask what it means and get an answer at the machine, so I can clear the fault without calling support.
- **PC fleet IT manager (buyer).** When our installed desktops lack an NPU, I want to add local AI with a module instead of replacing the PCs, so I can roll out an offline assistant to the fleet at a fraction of the refresh cost.

## Constraints

- **Profile `edge`**, chosen at `/npu:init`: modules for edge boxes, IPCs and PCs; not datacenter cards, not microcontroller-class parts.
- **Business model `commercial`**: module sales to OEMs and system integrators.
- **Pilot:** Sky130 through Tiny Tapeout run TTSKY27a, planned with a May 2027 submission deadline and shipping estimated for November 2027 [S9]. A Tiny Tapeout design is at most 8x2 tiles of about 167 x 108 µm each [S14], about 0.29 mm² [S14][A1], with 8 inputs, 8 outputs and 8 bidirectional pins [S14]. The pilot proves the engine's function bit-exact; it cannot hold a DRAM or PCIe interface.
- **Production:** the module chip needs a FinFET node, a PCIe Gen3 x4 interface and an LPDDR4X interface; it runs on the deferred commercial track (EDA vendor preference Synopsys).
- **Pilot budget envelope:** at most USD 0.5 M including people [A3].
- **Segments ruled out:** datacenter serving (profile mismatch), automotive (automotive profile off), microcontroller-class embedded NLP (no DRAM, milliwatt budgets), and stand-alone translation devices (no brief mention).

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1 to 5 with the anchored rubric of the product-ideation skill (revenue Value anchors, because the business model is commercial) [A2]. A weak criterion sinks the total, which is the intent.

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one criterion at 2 that new evidence could lift; `Drop` ideas with a criterion at 1, two or more criteria at 2, or a profile mismatch [A2].

Derived segments: (1) industrial PCs and edge AI boxes; (2) PCs without an integrated NPU; (3) kiosks, retail terminals and appliances with voice interaction; (4) edge SoC vendors licensing NPU IP.

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | M.2 2280 module that runs 1-3B LLMs and vision models in industrial PCs and edge boxes | Vision-only M.2 accelerators cannot hold LLM weights; GPUs break the fanless power budget | IPC and edge-box OEMs, system integrators | 4 | 3 | 3 | 36 | Pursue |
| IDEA-02 | The same module SKU as an add-in for PCs without an NPU (desktops, thin clients, laptops with a second M.2 2280 slot) | Installed PCs bought before AI PCs cannot run a local assistant; replacing them costs far more than a module | PC OEM business lines, IT integrators | 3 | 3 | 3 | 27 | Pursue |
| IDEA-03 | USB-C LLM accelerator dongle for laptops with no free M.2 slot | Most laptops use their only M.2 slot for the SSD | Laptop users, corporate IT | 3 | 3 | 2 | 18 | Park |
| IDEA-04 | DRAM-less vision-only M.2 module | Camera analytics in edge boxes | NVR and camera OEMs | 3 | 4 | 1 | 12 | Drop |
| IDEA-05 | 16 GB M.2 module for 7-8B-class models | Larger assistants at the edge | Edge server and robotics OEMs | 4 | 2 | 2 | 16 | Drop |
| IDEA-06 | Licensable NPU IP of the same engine for edge SoC vendors | SoC vendors lack a transformer-capable NPU block | Edge SoC vendors | 3 | 3 | 2 | 18 | Park |
| IDEA-07 | Voice-assistant module: speech recognition plus a small language model for kiosks and appliances | Cloud voice assistants add latency, cost and privacy risk | Kiosk and appliance OEMs | 3 | 3 | 2 | 18 | Park |
| IDEA-08 | Half-height PCIe card with four accelerator chips for edge servers | Multi-stream analytics plus LLM serving in a server | Edge server OEMs | 3 | 2 | 2 | 12 | Drop |

## Score rationale

- **IDEA-01 (Pursue).** Value 4: a named buyer with budget (IPC OEMs) in a growing base of 3.69 million Chinese IPC shipments in 2024 rising to a forecast 6.93 million in 2029 [S2], but the share that needs an LLM is not yet measured [A5]. Feasibility 3: the production chip needs licensed PCIe and LPDDR4X IP on a commercial FinFET node, while the Sky130 pilot can prove only the engine [S9][S14]. Differentiation 3: better on one buyer metric, decode speed on 3B models per module, because the planned 34.1 GB/s memory path [A1] bounds a 3B model at about 14 tokens/s [S10][A1] against 2.60 tokens/s measured on a Hailo-10H [S5]; Hailo's next firmware may close part of that gap [S4].
- **IDEA-02 (Pursue).** Same SKU and driver as IDEA-01, so it adds a channel, not a product. Value 3: AI PCs are forecast at 54.7% of 2026 PC shipments [S1], so the other 45.3% [S1] lack an NPU, but few of those PCs have a free M.2 2280 slot [A5]. Feasibility 3 and Differentiation 3 as IDEA-01.
- **IDEA-03 (Park).** Differentiation 2: a USB link adds latency and the module would compete with the laptop's own NPU. Trigger: revisit if S2 finds laptop OEMs asking for an external accelerator.
- **IDEA-06 (Park).** Differentiation 2 until the engine is proven; trigger: a licensee request after the pilot silicon passes bring-up.
- **IDEA-07 (Park).** Differentiation 2: speech workloads run on existing NPUs; trigger: if S2 finds kiosk OEMs need speech plus LLM in one module.
- **IDEA-04, IDEA-05, IDEA-08 (Drop).** IDEA-04 is me-too: Hailo-8 (26 TOPS, no external memory [S15]) and MemryX MX3 (24 TOPS, USD 149 [S8]) ship today. IDEA-05 needs 16 GB of DRAM and about 10 W, as EdgeCortix SAKURA-II does (10 W typical, 16 GB LPDDR4 [S12]); it is not a minimum viable product. IDEA-08 is a card, not a module, and multiplies the chip cost.

## Decision

Pursue IDEA-01 (industrial PCs and edge boxes, the lead segment) and IDEA-02 (PCs without an NPU), served by one module SKU and one software stack. Park IDEA-03, IDEA-06 and IDEA-07 with their triggers; drop IDEA-04, IDEA-05 and IDEA-08.

Next: `market-sizing` sizes the IPC and edge-box segment (IDEA-01) and the non-AI-PC add-in segment (IDEA-02); `nlp-workload-catalogue` lists 1 to 3B chat and summarisation workloads (Llama 3.2 1B and 3B [S10]) and the vision detection and classification workloads the boxes run; `mrd-writer` cites IDEA-01 and IDEA-02 as evidence; `business-case` uses the problem framing above.

## MVP scope

IDEA-01 and IDEA-02 are one scaled-down first product. Market references: Hailo-10H M.2 [S3], Axelera Metis M.2 [S6] and DeepX DX-M1 M.2 [S7]; S2 adds the others as `COMP-` rows.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak compute | Hailo-10H: 40 TOPS INT4, 20 TOPS INT8 [S3]; DX-M1: 25 TOPS INT8 [S7]; Metis: up to 214 TOPS [S6] | 20 TOPS INT4, 10 TOPS INT8 [A4] | Half of Hailo-10H; 40% of DX-M1 [S3][S7][A4] | Decode of 1-3B models is memory-bound [A1]; half the MAC array cuts die area, unit cost and NRE |
| Memory capacity and type | Hailo-10H: 4 or 8 GB LPDDR4/4X [S3]; DX-M1: 4 GB LPDDR5 [S7] | 4 GB LPDDR4X [A4] | Kept at the lower reference option [S3][A4] | Holds a 3B model at 4-bit (2,435 MB [S10]) plus KV cache |
| Memory bandwidth | Hailo-10H: not published [S3]; SAKURA-II: up to 68 GB/s [S12] | 64-bit LPDDR4X at 4266 MT/s, about 34.1 GB/s [S13][A1] | Not scaled: the decode lever [A4] | Bounds decode at about 14 tokens/s on a 3B model [S10][A1] |
| Largest model | Ara240: Llama2-7B at 14 tokens/s with up to 16 GB [S11]; Hailo-10H: 2B-class claims [S4] | 3B-class models at 4-bit [A4] | Scaled to the brief's 1-3B range [A4] | Fits in 4 GB with headroom for context [S10][A4] |
| Host interface | PCIe Gen3 x4 on Hailo-10H, Metis and DX-M1 [S3][S6][S7] | PCIe Gen3 x4 [A4] | Kept [A4] | Standard M.2 M-key host link |
| Form factor | Hailo-10H: M.2 2242 and 2280 [S3]; Metis and DX-M1: M.2 2280 [S6][S7] | M.2 2280 M-key only [A4] | 2242 variant removed [A4] | Two DRAM packages and the heatsink need the 80 mm length [A4] |
| Module power | Hailo-10H: 2.5 W typical [S3]; DX-M1: 2 to 5 W [S7]; Metis: 10 W TDP [S6] | At most 3 W typical and 5 W maximum [A4] | Same class as DX-M1 [S7][A4] | Passive cooling in an M.2 slot |
| Operating temperature | Hailo-10H: -40 to 85 °C [S3]; Metis: -20 to 70 °C [S6] | -20 to 70 °C ambient [A4] | Narrowed to the Metis standard range [S6][A4] | Industrial grade is a later SKU; it adds qualification cost |
| Host software | Hailo-10H: Linux, Windows and Android hosts [S3] | Linux on x86-64 and Arm64 hosts [A4] | Windows and Android removed from the MVP [A4] | Driver and runtime effort of a first product |
| Pilot silicon | Not applicable to the references | MAC slice with softmax and normalisation units on Sky130 TTSKY27a tiles, bit-exact [S9][S14][A4] | Function only, no production speed [A4] | Fits the open-shuttle budget and the tile area |

## Sources

- [S1] Gartner, "Gartner Says AI PCs Will Represent 31% of Worldwide PC Market by the End of 2025", press release, 2025-08-28, read 2026-12-14: 143,113 thousand AI PCs in 2026, 54.7% of PC shipments; the page does not define "AI PC". https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025
- [S2] IDC, China industrial computer market press release, 2025-06-19, read 2026-12-14: 3.69 million units shipped in 2024 (down 5.1%), 996,000 units in Q1 2025, forecast 6.93 million units in 2029; x86 holds over 80%. https://www.idc.com/resource-center/press-releases/idc-industry-transformation-shapes-market-opportunities-chinas-industrial-computer-market-stabilizes-and-rebounds/
- [S3] Hailo, Hailo-10H M.2 AI Acceleration Module product page, read 2026-12-14: 40 TOPS INT4 and 20 TOPS INT8, 2.5 W typical, 4 or 8 GB LPDDR4/4X on module, PCIe Gen3 x4, M.2 Key M 2242 and 2280, -40 to 85 °C, Linux, Windows and Android hosts. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S4] Hailo, "Hailo Announces General Availability of Hailo-10H Edge AI Accelerator with Generative AI Capabilities", press release, 2025-07-22, read 2026-12-14: first-token latency under 1 second and over 10 tokens per second on 2B language and vision-language models, 2.5 W typical. https://hailo.ai/?p=26236
- [S5] CNX Software, "Raspberry Pi AI HAT+ 2 review", 2026-01-20, read 2026-12-14: Hailo-10H measured 2.60 tokens/s on Llama3.2 3B and 6.74 tokens/s on Qwen 2.5 instruct 1.5B; the HAT sells for USD 130 with 8 GB. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S6] Axelera AI, Metis M.2 datasheet AX-000542-DS-9, issue 9, 2025-07-25, read 2026-12-14: up to 214 TOPS, 1 GB LPDDR4X, PCIe Gen3 x4, M.2 2280 M-key, TDP 10 W, typical 3.5 to 9 W, -20 to 70 °C. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S7] DigiKey, DEEPX DX-M1 M.2 AI Acceleration Module product highlight, page dated 2025-10-17, read 2026-12-14: 25 TOPS, 4 GB LPDDR5, PCIe Gen3 x4, M.2 2280 M-key, 1 W to 5 W in the text and 2 W to 5 W in the summary, USD 180. https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module
- [S8] Tom's Hardware, "MemryX launches USD 149 MX3 AI Accelerator Module capable of 24 TOPS", 2024-12-20, read 2026-12-14: four MX3 chips, no onboard DRAM, up to 42 million 8-bit parameters, 6 to 8 W. https://www.tomshardware.com/tech-industry/artificial-intelligence/memryx-launches-usd149-mx3-m-2-ai-accelerator-module-capable-of-24-tops-compute-power
- [S9] Tiny Tapeout, shuttle runs page, read 2026-12-14: TTSKY27a planned with a May 2027 submission deadline and shipping estimated November 2027; dates are estimates. https://www.tinytapeout.com/runs
- [S10] Meta, Llama 3.2 1B model card, read 2026-12-14: 1.23B and 3.21B parameters, released 2024-09-25, 4-bit groupwise weights with 8-bit dynamic activations in the quantised variants; SpinQuant file sizes 1,083 MB (1B) and 2,435 MB (3B). https://huggingface.co/meta-llama/Llama-3.2-1B
- [S11] NXP, Ara240 DNPU fact sheet, read 2026-12-14: up to 40 eTOPS, up to 16 GB LPDDR4, PCIe Gen4 x4, 6.5 W typical, Llama2-7B at 14 output tokens/s. https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S12] EdgeCortix, SAKURA-II modules and cards page, read 2026-12-14: M.2 module with 60 TOPS INT8, 16 GB LPDDR4 at up to 68 GB/s, PCIe Gen3 x4, 10 W typical; 8 GB module USD 249. https://edgecortix.com/en/products/sakura-modules-and-cards
- [S13] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin for the fastest speed grade; each die is 2 channels x 16 I/O (x32). https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S14] Tiny Tapeout, ttsky-verilog-template `info.yaml`, read 2026-12-14 (copy dated 2026-11-04): a single tile is about 167 x 108 µm; valid sizes 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2; eight input, eight output and eight bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S15] Hailo, Hailo-8 AI accelerator product page, read 2026-12-14: 26 TOPS, 2.5 W typical, does not require external memory. https://hailo.ai/products/ai-accelerators/hailo-8-ai-accelerator/

## Assumptions

- [A1] Arithmetic, not a measurement. Bandwidth = 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s (x32 would give 17.1 GB/s). Decode upper bound = bandwidth ÷ bytes read per token, taking the whole 4-bit model file as read each token: 34.1 ÷ 2.435 ≈ 14.0 tokens/s for Llama 3.2 3B and 34.1 ÷ 1.083 ≈ 31.5 tokens/s for 1B. Real decode reaches a fraction of the bound. Tile area 16 × 167 µm × 108 µm ≈ 0.29 mm².
- [A2] Scoring method of this file: product of three 1 to 5 ratings on the product-ideation rubric (revenue anchors), decision rule as stated under Scoring.
- [A3] Pilot budget envelope set by the example's product owner for an open-shuttle pilot, people included; the NRE model checks it.
- [A4] MVP scale chosen by the product manager (the example's product owner): half the Hailo-10H compute, the reference memory class at 4 GB with a 64-bit bus, PCIe Gen3 x4 and M.2 2280 kept, power in the DX-M1 class, the Metis standard temperature range, Linux hosts only. S3 turns these into requirements.
- [A5] Judgement, not measured: the share of IPCs and of non-AI PCs that would add an LLM-capable module, and how many PCs have a free M.2 2280 slot; market sizing makes these explicit assumptions with low and high values.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: eight ideas scored; IDEA-01 and IDEA-02 pursued; MVP scope declared against Hailo-10H, Metis M.2 and DX-M1 |
| 0.2 | 2026-12-14 | product-manager | Pre-gate review: evidence tags added to two MVP-scope cells |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
