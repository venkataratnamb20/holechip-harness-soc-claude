# Competitors: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-COMPETITORS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: client-npu-ip · Segment: client laptop and desktop SoCs (licensable NPU IP), from the MRD · As of: 2026-12-14

## Method

- Two groups of rows. **Integrated client NPUs** (Intel, AMD, Qualcomm, Apple, CIX) are not for licence, but they set the performance a licensee's SoC is compared with. **Licensable NPU IP** (Arm, Cadence, MIPS, Ceva, VeriSilicon, Quadric, Expedera) is the direct competition for CN-4K licences.
- One row per product or IP configuration; an IP row names the configuration whose peak it quotes in parentheses.
- Numbers are copied as the source states them, in normalised units: TOPS (dense, at the precision named first in Precision), W, GB, GB/s. Unknown values are `n/a`, never blank and never guessed.
- Power (W) carries its basis after the number. No vendor in this table publishes NPU-only power, so every Power cell is `n/a`.
- A value derived from a source carries an `[A#]` tag that names the formula.
- Confidence: `High` = vendor datasheet that states the conditions, or an MLPerf-audited result; `Medium` = vendor page, brief, press release or conference slide without full conditions; `Low` = third-party report, estimate, pre-silicon or unresolved conflict. A row takes the lowest level among its key cells (Peak TOPS, Precision, Power, Memory).

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-intel-npu-4 | Intel | NPU 4 (Core Ultra 200V, Lunar Lake) | Client NPU, in-house | TSMC 3 nm compute tile [S3] | 48 | INT8; FP16 (24 [A1]) | n/a | n/a | Scratchpad size not published; shares the on-package LPDDR5X | On-die SoC fabric | OpenVINO; Windows NPU driver listed by MLPerf Client [S24] | [S1][S2][S3][S24] | Medium |
| COMP-intel-npu-5 | Intel | NPU 5 (Core Ultra series 3, Panther Lake) | Client NPU, in-house | Intel 18A processor [S5] | 50 | INT8; FP8 (50 [A2]); FP16 (25 [A2]) | n/a | n/a | 4.5 MB scratchpad, 256 KB L2 [S4]; shares system LPDDR5X | On-die SoC fabric | OpenVINO; Windows NPU driver [S24] | [S4][S5][S24] | Low |
| COMP-amd-xdna-2 | AMD | XDNA 2 (Ryzen AI 300, Strix Point) | Client NPU, in-house | TSMC N4P [S7] | 50 | INT8; Block FP16 (n/a) | n/a | n/a | On-chip SRAM 1.6 times XDNA 1, size not stated [S6]; shares system LPDDR5X | On-die SoC fabric | Ryzen AI Software; Windows NPU driver [S24] | [S6][S7][S24] | Low |
| COMP-amd-xdna-2-400 | AMD | XDNA 2 (Ryzen AI 400, up to 60 TOPS) | Client NPU, in-house | TSMC N4X [S8] | 60 | INT8 [A3] | n/a | n/a | Shares system memory up to 8,533 MT/s [S8] | On-die SoC fabric | Ryzen AI Software; Windows NPU driver [S24] | [S8][S24] | Low |
| COMP-qualcomm-snapdragon-x2-elite | Qualcomm | Snapdragon X2 Elite (Hexagon NPU) | Client NPU, in-house | 3 nm [S10] | 80 | INT8 [S10] | n/a | n/a | Shares LPDDR5X-9523, 128-bit, 152 GB/s on X2 Elite [S10] | On-die SoC fabric | Qualcomm AI Runtime (QNN), ONNX Runtime; Windows NPU driver [S24] | [S9][S10][S24] | Low |
| COMP-qualcomm-snapdragon-x-elite | Qualcomm | Snapdragon X Elite (Hexagon NPU) | Client NPU, in-house | n/a | 45 | n/a (precision not stated) | n/a | n/a | Shares system LPDDR5X | On-die SoC fabric | Qualcomm AI Runtime (QNN); Windows NPU driver [S24] | [S10][S24] | Low |
| COMP-apple-m5-neural-engine | Apple | M5 Neural Engine (16 cores) | Client NPU, in-house | Third-generation 3 nm [S11] | n/a | n/a | n/a | n/a | Shares 153 GB/s unified memory [S11] | On-die SoC fabric | n/a | [S11] | Medium |
| COMP-cix-p1-npu | CIX | P1 NPU (NPU vendor not named) | Client SoC NPU, origin not disclosed | TSMC 6 nm [S23] | 28.8 | n/a for the peak; supports INT4, INT8, INT16, FP16, BF16, TF32 [S23] | n/a | n/a | n/a | On-die SoC fabric | n/a | [S23] | Low |
| COMP-arm-ethos-u85 | Arm | Ethos-U85 (2,048 MACs) | Edge NPU IP, licensable | n/a (licensee node) | 4 | INT8 weights with INT8 or INT16 activations; 2:4 sparsity doubles throughput [S13] | n/a | n/a | Internal SRAM 29 to 267 KB [S13] | Up to six 128-bit AXI5 [S13] | TOSA operator set [S12] | [S12][S13] | Medium |
| COMP-cadence-neo-npu | Cadence | Neo NPU (32K MACs) | Edge and client NPU IP, licensable | n/a (licensee node) | 80 | n/a for the peak; INT4, INT8, INT16, FP16, BF16 options [S14] | n/a | n/a | Local UBUF 16 kB to 32 MB [S14] | AXI 128, 256 or 512 bits [S14] | NeuroWeave SDK [S14] | [S14] | Low |
| COMP-mips-arc-npx6 | MIPS | ARC NPX6 (96K MACs, one engine) | NPU IP, licensable | n/a (licensee node) | 250 | n/a for the peak; FP16 and BF16 optional; vendor quotes over 440 TOPS with sparsity [S15] | n/a | 30 (vendor "up to", conditions not stated) [S15] | L1 per core and shared L2, sizes not stated [S15] | n/a | MetaWare MX NN SDK (PyTorch, TensorFlow, ONNX) [S15] | [S15] | Medium |
| COMP-ceva-neupro-m | Ceva | NeuPro-M (largest single core) | NPU IP, licensable | n/a (licensee node) | 256 | n/a (precision not stated) | n/a | 350 (vendor "up to", conditions not stated) [S16] | n/a | n/a | CDNN compiler and runtime; TVM, ONNX [S16] | [S16] | Low |
| COMP-verisilicon-mobile-npu | VeriSilicon | Mobile NPU (ultra-low-energy NPU IP, 40+ TOPS) | Mobile and client NPU IP, licensable | n/a (licensee node) | 40 | n/a; mixed precision, not itemised; vendor says scaling beyond 40 TOPS [S17] | n/a | n/a | n/a | n/a | TensorFlow Lite, ONNX, PyTorch [S17] | [S17][S18] | Low |
| COMP-quadric-chimera-qc-perform | Quadric | Chimera QC Perform (28 TOPS) | Edge and client GPNPU IP, licensable | n/a (licensee node) | 28 | INT8; FP16 (14 [A4]); optional 4-bit weights [S19] | n/a | n/a | Tightly coupled L2 RAM, size user-selected [S19] | AXI up to 1,024 bits per cycle [S19] | C++-programmable processing elements [S19] | [S19][S20] | Medium |
| COMP-expedera-origin-e6 | Expedera | Origin E6 (18K MACs) | Edge NPU IP, licensable | 7 nm test chip [S21] | n/a | INT8 [S21] | n/a | 18 (vendor "up to", at 7 nm) [S21] | n/a | n/a | n/a | [S21][S22] | Low |

## Gaps and conflicts

- **Power and area.** No integrated client NPU (Intel, AMD, Qualcomm, Apple) publishes NPU-only power or area; die-shot annotations of Lunar Lake [S3] and Strix Point [S7] give no NPU area in mm². Intel claims 2x performance per watt for NPU 4 over NPU 3 [S1][S2] and AMD twice the power efficiency of XDNA 1 [S6], both relative. TOPS/W is therefore `n/a` for every integrated NPU.
- **IP efficiency claims without conditions.** MIPS (up to 30 TOPS/W) [S15], Ceva (up to 350 TOPS/W) [S16] and Expedera (up to 18 TOPS/W at 7 nm) [S21] state no precision, sparsity, voltage or workload; they are not comparable with each other and are flagged as marketing figures. Ceva's figure is an order of magnitude above the others and is treated with Low confidence.
- **Cadence Neo peak.** The same page states "up to 80 TOPS" and "GOPs to 100 TOPS" [S14]; the row keeps 80 and is Low until resolved.
- **AMD process.** TechPowerUp names TSMC N4P for Strix Point [S7]; Tom's Hardware (2026) says Ryzen AI 400 uses "the same process as Strix Point, TSMC N4X" [S8]. Unresolved; process is not a key cell.
- **Intel NPU 3 baseline.** Intel's Hot Chips slide gives 11 TOPS for NPU 3 [S1]; TechPowerUp gives 12 [S2]. Not used in the scorecard.
- **Ownership.** Synopsys's ARC NPX6 is now sold under the MIPS brand, which the page labels "MIPS by GF" (GlobalFoundries); the page still links Synopsys datasheets [S15].
- **Unnamed products.** VeriSilicon's 40+ TOPS mobile NPU has no product name or itemised precisions [S17]; the CIX P1's NPU vendor is not named, and only the whole SoC's 28 W TDP is published, not NPU power [S23].
- **Configurations.** IP rows quote the largest configuration (Ethos-U85 2,048 MACs, Neo 32K MACs, NPX6 96K MACs). The configurations closest to CN-4K's 4,096 MACs (NPX6 4K, Neo 4K to 8K, Expedera E6 4.5K) publish no clock, so no TOPS figure exists for them [S14][S15][S21].
- **Status.** Intel NPU 5 and Snapdragon X2 Elite ship in 2026 PCs [S5][S9]; Ryzen AI 400 was announced on 2026-01-06 [S8]; Expedera's Origin Evolution (2025) targets phones, cars and data centres, not PCs [S22].
- **Research budget.** Not fetched in this run and left out: Imagination's NPU IP, MediaTek's Chromebook NPU, the open-source Coral NPU, Hailo and DEEPX modules (modules are not licensable IP), and Ceva's own product page (fetch refused). The Ceva row rests on a catalogue listing [S16].

## Sources

- [S1] Intel, Hot Chips 2024 Lunar Lake presentation, August 2024: NPU 4 with 6 neural compute engines, 48 TOPS; NPU 3 at 11 TOPS; 2x performance at iso power. https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf (accessed 2026-12-14)
- [S2] TechPowerUp, "Intel Lunar Lake Technical Deep Dive", page 6, 2024: 2,048 INT8 or 1,024 FP16 MACs per cycle per engine; INT8 and FP16; 2x performance per watt over NPU 3. https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html (accessed 2026-12-14)
- [S3] Tom's Hardware, "Intel Lunar Lake CPU gets die annotation", 2024-10-04: compute tile on TSMC 3 nm; NPU about the size of the P-core cluster; no mm² given. https://www.tomshardware.com/pc-components/cpus/intel-lunar-lake-cpu-gets-die-annotation-four-skymont-e-cores-slightly-bigger-than-one-lion-cove-p-core (accessed 2026-12-14)
- [S4] PCWorld, "Panther Lake unveiled: a deep dive into Intel's next-gen laptop CPU", 2025-10-09: NPU 5 at 50 TOPS; three engines; 4,096 INT8 and 2,048 FP16 MACs per cycle per engine; FP8; 4.5 MB scratchpad, 256 KB L2, 6 SHAVE DSPs. https://www.pcworld.com/article/2928765/panther-lake-unveiled-a-deep-dive-into-intels-next-gen-laptop-cpu.html (accessed 2026-12-14)
- [S5] Intel Newsroom, "Introducing Panther Lake by the numbers", 2025-10-14: built on Intel 18A; up to 180 platform TOPS. https://www.intel.com/content/www/us/en/newsroom/news/client-computing/introducing-panther-lake-by-the-numbers.html (accessed 2026-12-14)
- [S6] Tom's Hardware, AMD Zen 5 and XDNA 2 deep dive, page 5, 2024: 50 TOPS INT8; 32 AI Engine tiles; block floating point; 1.6 times XDNA 1's on-chip memory; up to eight concurrent streams; per-column power gating; twice XDNA 1's power efficiency. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5 (accessed 2026-12-14)
- [S7] TechPowerUp, "AMD Strix Point Silicon Pictured and Annotated", 2024-07-29: TSMC N4P; 32 AI engine tiles, 50 TOPS; die 12.06 × 18.71 mm. https://techpowerup.com/325035/amd-strix-point-silicon-pictured-and-annotated (accessed 2026-12-14)
- [S8] Tom's Hardware, AMD Ryzen AI 400 series, 2026-01-06: NPU up to 60 TOPS (50 TOPS on lower SKUs); TSMC N4X, the same process as Strix Point; memory up to 8,533 MT/s. https://www.tomshardware.com/pc-components/cpus/amds-ryzen-ai-400-series-includes-the-first-copilot-desktop-cpu-team-red-refreshes-zen-5-apus-and-strix-halo (accessed 2026-12-14)
- [S9] Qualcomm, press release on Snapdragon X2 Elite Extreme and X2 Elite, 2025-09-24: Hexagon NPU with 80 TOPS; devices expected 1H26. https://www.qualcomm.com/news/releases/2025/09/new-snapdragon-x2-elite-extreme-and-snapdragon-x2-elite-are-the- (accessed 2026-12-14)
- [S10] Tom's Hardware, Snapdragon X2 Elite Extreme and Elite, 2025-09-24: 3 nm; 80 TOPS NPU at INT8, 78% more than the previous 45 TOPS NPU; LPDDR5X-9523, 128-bit, 152 GB/s on X2 Elite. https://www.tomshardware.com/pc-components/cpus/qualcomms-new-snapdragon-x2-elite-extreme-and-elite-chips-for-pcs-stretch-up-to-a-record-5-ghz-3nm-arm-chips-sport-new-oryon-prime-cores (accessed 2026-12-14)
- [S11] Apple Newsroom, "Apple unleashes M5", 2025-10-15: 16-core Neural Engine; third-generation 3 nm; 153 GB/s unified memory bandwidth; no TOPS figure. https://www.apple.com/newsroom/2025/10/apple-unleashes-m5-the-next-big-leap-in-ai-performance-for-apple-silicon/ (accessed 2026-12-14)
- [S12] Arm, Ethos-U85 product page, undated: 128 to 2,048 MACs, 256 GOP/s to 4 TOPS at 1 GHz; native transformer support; TOSA; 20% more energy efficient than Ethos-U55 and U65. https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85 (accessed 2026-12-14)
- [S13] Arm Newsroom, "Arm Ethos-U85: Addressing the High Performance Demands of IoT in the Age of AI", 2024-04-09: INT8 weights with INT8 or INT16 activations; 2:4 sparsity doubles throughput; up to six 128-bit AXI5 interfaces; internal SRAM 29 to 267 KB; up to 85% utilisation on popular networks. https://newsroom.arm.com/blog/ethos-u85 (accessed 2026-12-14)
- [S14] Cadence, Neo NPU product page, 2024-03-06: 256 to 32K MACs; up to 80 TOPS (and "GOPs to 100 TOPS"); INT4, INT8, INT16, FP16, BF16; local UBUF 16 kB to 32 MB; AXI 128, 256 or 512 bits; NeuroWeave SDK; ISO 26262 ASIL-B support. https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html (accessed 2026-12-14)
- [S15] MIPS, ARC NPX6 product page, modified 2026-06-03: 1K to 96K MACs per core; over 250 TOPS per engine, over 440 TOPS with sparsity; up to 30 TOPS/W; optional FP16 and BF16; MetaWare MX NN SDK; branded "MIPS by GF". https://mips.com/processor-solutions/arc-npx6/ (accessed 2026-12-14)
- [S16] Design & Reuse, Ceva NeuPro-M IP listing, undated (2024 footer): 4 to 256 TOPS per core; above 1,200 TOPS multi-core; up to 350 TOPS/W; CDNN compiler; TVM and ONNX; ISO 26262 ASIL-B. https://us.design-reuse.com/sip/npu-ip-family-for-generative-and-classic-ai-with-highest-power-efficiency-scalable-and-future-proof-ip-50318/ (accessed 2026-12-14)
- [S17] VeriSilicon, press release on its ultra-low-energy NPU IP, 2025-06-09: scaling beyond 40 TOPS; mixed precision; LLaMA-7B on device; TensorFlow Lite, ONNX, PyTorch. https://verisilicon.com/en/PressRelease/mobileNPU (accessed 2026-12-14)
- [S18] VeriSilicon, press release, 2024-02-29: NPU IP in over 100 million AI-enabled chips, 128 SoCs from 72 licensees. https://verisilicon.com/en/PressRelease/NPU100M (accessed 2026-12-14)
- [S19] Edge AI and Vision Alliance (Quadric press release), 2024-07-16: QC Nano up to 7 TOPS, QC Perform 4 to 28 TOPS, QC Ultra up to 108 TOPS in 3 nm; INT8 MACs, optional FP16 MAC at half the INT8 rate, optional 4-bit weights; C++-programmable processing elements; AXI up to 1,024 bits per cycle; up to 1.7 GHz in 3 nm. https://www.edge-ai-vision.com/2024/07/quadrics-3rd-generation-chimera-gpnpu-product-family-expands-to-864-tops-adds-automotive-grade-safety-enhanced-versions/ (accessed 2026-12-14)
- [S20] TechCrunch via Yahoo Finance, "Quadric rides the shift from cloud AI to on-device inference", 2026-01-22: licensees in printers, cars and AI laptops; first products ship in laptops in 2026. https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html (accessed 2026-12-14)
- [S21] Design & Reuse (Expedera press release), "Expedera Introduces Its Origin Neural Engine IP", 2021-04-19: up to 18 TOPS/W at 7 nm, 2,000 ResNet-50 inferences/s/W claimed; E2 2.25K to 9K, E6 4.5K to 18K, E8 36K to 54K INT8 MACs; 7 nm test chip. https://us.design-reuse.com/news/49825/expedera-neural-engine-ip-ai-inference.html (accessed 2026-12-14)
- [S22] Edge AI and Vision Alliance, "Expedera's Origin Evolution NPU IP Brings Generative AI to Edge Devices", 2025-06-04: up to 128 TFLOPS per core; smartphones, automotive and data centres. https://www.edge-ai-vision.com/2025/06/expederas-origin-evolution-npu-ip-brings-generative-ai-to-edge-devices/ (accessed 2026-12-14)
- [S23] CNX Software, CIX P1 in the MetaComputing AI PC, 2025-12-04: NPU up to 28.8 TOPS, vendor not named; INT4 to TF32; TSMC 6 nm; 28 W TDP. https://www.cnx-software.com/2025/12/04/metacomputing-ai-pc-with-framework-laptop-13-features-cix-p1-12-core-arm-processor-with-up-to-45-tops/ (accessed 2026-12-14)
- [S24] MLCommons, MLPerf Client page, version 2.5, undated: Intel NPU driver, AMD Ryzen AI NPU and hybrid configurations, and Snapdragon X Elite and X2 Elite NPU drivers listed. https://mlcommons.org/benchmarks/client/ (accessed 2026-12-14)

## Assumptions

- [A1] Intel NPU 4 FP16 peak = 48 TOPS × 1,024 ÷ 2,048 = 24 TOPS, from the per-engine MAC counts the source states [S2].
- [A2] Intel NPU 5 FP8 peak equals its INT8 peak (50 TOPS), reading the source's "4.096 MACs/cycle" for FP8 as 4,096; FP16 peak = 50 × 2,048 ÷ 4,096 = 25 TOPS [S4].
- [A3] The Ryzen AI 400 article does not state the precision of its 60 TOPS; INT8 is assumed, as for XDNA 2 [S6].
- [A4] Quadric FP16 peak = 28 TOPS ÷ 2, from "16-bit floating point MAC at half the INT8 throughput" [S19].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: 8 integrated client NPUs and 7 licensable NPU IP rows with sources and confidence |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
