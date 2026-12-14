# Seed landscape: products and primary sources by segment

Reference for the `datasheet-mining` skill. Compiled 2026-12-13 from the plugin's landscape research (`${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`) and the vendor pages it cites. It lists **commercial products only, names and URLs only, no figures**: fetch each page again and extract the numbers in your own run, because vendor pages change. Ownership notes come from that research. Open-source IP competitors are in `open-ip-landscape.md`.

**As-of projects.** These are 2024–2026 products. When the project's `as_of` date (`npu-state show --json`) is earlier, keep only products announced on or before it, and look for that era's products with the channels in `finding-competitors.md`.

## Edge accelerators and edge NPU IP

| Vendor | Product | Kind | Primary source |
| --- | --- | --- | --- |
| Hailo | Hailo-10H | Chip and M.2 module | https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ |
| NXP (formerly Kinara) | Ara240 | Discrete NPU | https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf |
| Arm | Ethos-U85 | NPU IP | https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85 |
| Cadence | Neo NPU | NPU IP | https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html |
| MIPS (formerly Synopsys) | ARC NPX6 | NPU IP | https://mips.com/processor-solutions/arc-npx6/ |
| Ceva | NeuPro-M | NPU IP | https://www.ceva-ip.com/product/ceva-neupro-m/ |
| Axelera | Metis, Europa | Chips and cards | https://axelera.ai/ai-accelerators |
| SiMa.ai | Modalix | SoC | https://sima.ai/wp-content/uploads/2026/06/Modalix-MLSoC-Product-Brief_v1.3.pdf |
| DEEPX | DX-M1 | Chip | https://newsroom.deepx.ai/insights/deepx-products-explained-simply |

## Client, PC and mobile NPUs (engine inside an SoC)

| Vendor | Product | Primary or best available source |
| --- | --- | --- |
| Intel | Lunar Lake NPU 4 | https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf |
| Intel | Panther Lake NPU 5 | https://www.jonpeddie.com/techwatch/intel-npu5-in-panther-lake/ (third party: Low until an Intel document is found) |
| AMD | XDNA 2 (Ryzen AI 300 and 400) | https://www.tomshardware.com/pc-components/cpus/amds-ryzen-ai-400-series-includes-the-first-copilot-desktop-cpu-team-red-refreshes-zen-5-apus-and-strix-halo (third party) |
| Qualcomm | Snapdragon X2 Elite Hexagon NPU | https://www.qualcomm.com/laptops/products/snapdragon-x2-elite |
| Qualcomm | Snapdragon 8 Elite Gen 6 Hexagon NPU | https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Snapdragon-8-Elite-Gen-6-Product-Brief.pdf |
| Apple | M5 Neural Engine | https://www.apple.com/newsroom/2025/10/apple-unleashes-m5-the-next-big-leap-in-ai-performance-for-apple-silicon/ |
| MediaTek | Dimensity 9500 NPU | https://www.mediatek.com/products/smartphones/mediatek-dimensity-9500 |

## Datacenter inference (datacenter profile only)

| Vendor | Product | Primary source |
| --- | --- | --- |
| NVIDIA | GB300 | https://www.nvidia.com/en-us/data-center/gb300-nvl72/ |
| Google | Ironwood TPU | https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/ironwood-tpu-age-of-inference/ |
| Tenstorrent | Blackhole | https://tenstorrent.com/hardware/blackhole |
| FuriosaAI | RNGD | https://developer.furiosa.ai/latest/en/overview/rngd.html |
| d-Matrix | Corsair | https://www.servethehome.com/d-matrix-corsair-in-memory-computing-for-ai-inference-at-hot-chips-2025/ (third party) |
| SambaNova | SN50 RDU | https://sambanova.ai/products/rdu-ai-chips |
| Cerebras | WSE-3 | https://www.cerebras.ai/press-release/cerebras-announces-third-generation-wafer-scale-engine |

## Open-source IP

Listed separately in `open-ip-landscape.md`.
