# Seed landscape: products and primary sources by segment

Reference for the `datasheet-mining` skill. Compiled 2026-12-13 (wireless MCUs and camera SoCs added 2026-12-14) from the plugin's landscape research (`${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`) and the vendor pages it cites. It lists **commercial products only, names and URLs only, no figures**: fetch each page again and extract the numbers in your own run, because vendor pages change. Ownership notes come from that research. Open-source IP competitors are in `open-ip-landscape.md`.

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

## Secure wireless MCUs (embedded profile)

Bluetooth LE, Thread, Zigbee and Matter SoCs, the competitors of a secure IoT MCU with a small NPU. Each page was opened on 2026-12-14 and names the product; re-read it for figures (radio current, sensitivity, TX power, sleep current, security certification).

| Vendor | Product | Kind | Primary source |
| --- | --- | --- | --- |
| Nordic Semiconductor | nRF54L15 | Wireless SoC (Bluetooth LE, Matter, Thread, Zigbee) | https://www.nordicsemi.com/Products/nRF54L15 |
| Silicon Labs | EFR32MG24 | Multiprotocol wireless SoC with an ML accelerator and Secure Vault | https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs |
| STMicroelectronics | STM32WBA55 (STM32WBA55CG) | Wireless MCU (Bluetooth LE and 802.15.4); the page states a SESIP level 3 target | https://www.st.com/en/microcontrollers-microprocessors/stm32wba55cg.html |
| Espressif | ESP32-H2 | Bluetooth LE and 802.15.4 SoC, RISC-V core (datasheet v1.3) | https://documentation.espressif.com/esp32-h2_datasheet_en.html |

Security certificates are published by the certification bodies, not only by vendors: search the PSA Certified product database (https://products.psacertified.org/) for each product before scoring certification.

## Camera and vision SoCs (edge or embedded profile)

IP-camera, doorbell and smart-camera SoCs with ISP, video encoder and NPU. Each page was opened on 2026-12-14. Some vendors publish no product page that could be reached; for those the row cites a datasheet copy hosted by a distributor or the vendor's PSA Certified listing, which confirms the product and its target market but carries no performance figures.

| Vendor | Product | Kind | Primary or best available source |
| --- | --- | --- | --- |
| Rockchip | RV1106 | Vision processor SoC for IP cameras (NPU, ISP, H.265/H.264 encoder); datasheet Rev 1.8, hosted by a distributor | https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf |
| Rockchip | RV11xx series (RV1103, RV1106, RV1109, RV1126) | PSA Certified Level 1 listing, "AI vision processor SoC for IPC/CVR" | https://products.psacertified.org/products/rv11xx-series |
| Ambarella | CV25 (CV25S) | Computer-vision SoC for IP cameras (CVflow, ISP, 4KP30 encode); product brief dated November 2022 | https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf |
| Texas Instruments | AM62A (AM62A7) | Vision SoC with deep-learning accelerator and RGB-IR ISP for one or two cameras | https://www.ti.com/product/AM62A7 |
| SigmaStar | SSC37x family (with SAV5xx, SAV6xx, SSU939x) | PSA Certified Level 1 listing, "AI vision processor for IPC" | https://products.psacertified.org/products/sigmastar-sav5xx-sav6xx-ssc37x-ssu939x-product-family |
| Novatek | NT98530 (NT98530PG) | PSA Certified Level 1 listing, "CV/AI platform IP camera SoC" | https://products.psacertified.org/products/nt98530pg |

The PSA Certified listings and the distributor-hosted datasheet are not the vendor's own product pages: give figures taken only from them Medium confidence at most, and look for the vendor's datasheet before G1.

## Open-source IP

Listed separately in `open-ip-landscape.md`.
