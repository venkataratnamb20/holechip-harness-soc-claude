# Competitors: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-COMPETITORS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: secure-iot-mcu · Segment: secure multiprotocol wireless MCUs (Bluetooth LE and 802.15.4) for smart-home and industrial IoT nodes, profile `embedded` · As of: 2026-12-14

## Method

- One row per product family member that sells into the segment of the MRD (`docs/product-research/concept/mrd.md`). The STM32U585 has no radio; it is kept as the security-certification reference the MRD cites, and it is left out of the scorecard.
- Non-ML SoC adaptation of the datasheet-mining skill: Peak TOPS is the NPU's dense figure where the vendor states one, else `n/a`; Precision lists the NPU and crypto engines; Memory lists NVM and SRAM; Interfaces lists the radio protocols, TX power and sensitivity; Software lists the SDK and the security certification.
- Power (W) is not a TDP for this class. It holds the radio receive power at 1 Mbit/s Bluetooth LE, computed as the vendor's RX current × 3.0 V [A1], because that is the one power figure every vendor publishes on the same basis. Sleep currents and TX currents go to `benchmarks.md`.
- Numbers are copied as stated; unknown values are `n/a`. Confidence follows the skill's rules: a vendor product page without full test conditions is `Medium`.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-nordic-semiconductor-nrf54l15 | Nordic Semiconductor | nRF54L15 | Secure wireless MCU (Bluetooth LE, 802.15.4) | n/a | n/a | No NPU; crypto engine with side-channel leakage protection; Cortex-M33 at 128 MHz with DSP and FPU plus a 128 MHz RISC-V coprocessor | 0.0102 RX 1M at 3 V [A1] | n/a | 1.5 MB NVM; 256 KB RAM | Bluetooth LE with Channel Sounding, 802.15.4 (Thread, Zigbee, Matter); up to +8 dBm; -96 dBm (1M LE), -101 dBm (802.15.4) | nRF Connect SDK; PSA Certified Level 1 (issued 2026-01-15); distributor price from USD 2.96 | [S1], [S8], [S9] | Medium |
| COMP-nordic-semiconductor-nrf54lm20b | Nordic Semiconductor | nRF54LM20B | Secure wireless MCU with NPU | n/a | n/a | Axon NPU at 128 MHz, precision not stated, inference up to 15x faster than the CPU; crypto engine with side-channel leakage protection; Cortex-M33 at 128 MHz | 0.0099 RX 1M at 3 V [A1] | n/a | 2 MB NVM; 512 KB RAM | Bluetooth LE with Channel Sounding, 802.15.4 (Thread, Zigbee, Matter); up to +8 dBm; -96 dBm (1M LE), -101 dBm (802.15.4); high-speed USB | nRF Connect SDK and Nordic Edge AI Lab; PSA level not stated | [S2], [S3] | Medium |
| COMP-silicon-labs-efr32mg24 | Silicon Labs | EFR32MG24 | Secure wireless MCU with ML accelerator | n/a | n/a | AI/ML accelerator (matrix vector unit), precision not stated; AES-128/192/256, ChaCha20-Poly1305, SHA-1 and SHA-2, ECDSA and ECDH P-192 to P-521, Ed25519; Cortex-M33 at 78 MHz | 0.0132 RX 1M at 3 V [A1] | n/a | Up to 1536 kB flash; up to 256 kB RAM | Bluetooth LE 6.0, 802.15.4 (Matter, Thread, Zigbee); up to +19.5 dBm; -97.6 dBm (1M LE), -105.4 dBm (802.15.4) | TensorFlow Lite for Microcontrollers support; Secure Vault High or Mid (DPA countermeasures, PUF key management, anti-tamper); PSA level not stated | [S4], [S5], [S17] | Medium |
| COMP-stmicroelectronics-stm32wba55 | STMicroelectronics | STM32WBA55 | Secure wireless MCU (Bluetooth LE, 802.15.4) | n/a | n/a | No NPU; two AES co-processors (one DPA-resistant), DPA-resistant PKA, HASH, TRNG; Cortex-M33 at 100 MHz | 0.0132 RX 1M at 3 V [A1] | n/a | 1 MB flash; 128 KB SRAM | Bluetooth LE 5.4, 802.15.4 (OpenThread, Zigbee); up to +10 dBm; -96 dBm (1M LE), -97.5 dBm (802.15.4) | STM32Cube; SESIP level 3 target certification | [S6], [S7] | Medium |
| COMP-alif-semiconductor-balletto-b1 | Alif Semiconductor | Balletto B1 | Wireless MCU with NPU | 22 nm FD-SOI | 0.046 [A2] | INT8 [A2] on Arm Ethos-U55 with 128 MACs per clock; Cortex-M55 at 160 MHz with Helium; Cortex-M0+ security CPU and secure enclave | 0.0045 RX 1M at 3 V [A1] | n/a | Up to 4 MB NVM and RAM at 1:1; the B1 kit carries 2 MB SRAM and 1.8 MB NVM | Bluetooth LE 5.3 with LE Audio, 802.15.4; USB HS; OctalSPI | Secure enclave; PSA level not stated; StartKit about USD 50 | [S10], [S11] | Medium |
| COMP-espressif-esp32-h2 | Espressif | ESP32-H2 | Wireless MCU (Bluetooth LE, 802.15.4) | n/a | n/a | No NPU; ECC secure boot, AES-128/256-XTS flash encryption, ECDSA, HMAC; single-core 32-bit RISC-V | n/a | n/a | 320 KB SRAM; 2 or 4 MB in-package flash | Bluetooth 5 (LE), 802.15.4 (Thread 1.3 certified component, Zigbee) | ESP-IDF; certification level not stated | [S12] | Medium |
| COMP-texas-instruments-cc2340r5 | Texas Instruments | CC2340R5 | Low-cost wireless MCU (Bluetooth LE, 802.15.4) | n/a | n/a | No NPU; AES-128 accelerator and RNG; Cortex-M0+ at 48 MHz | 0.0159 RX 1M at 3 V [A1] | n/a | Up to 512 KB flash; up to 64 KB SRAM | Bluetooth LE 5.4, Zigbee and Thread; up to +8 dBm; -96.5 dBm (1M LE), -98 dBm (802.15.4) | TI SDK; certification level not stated; family from USD 0.79 at 1,000 units (2022) | [S13], [S14] | Medium |
| COMP-stmicroelectronics-stm32u585 | STMicroelectronics | STM32U585 | Secure general-purpose MCU (no radio; security reference) | n/a | n/a | No NPU; hardened AES and PKA against side-channel analysis, hardware unique key, active tamper detection; Cortex-M33 | n/a | n/a | Series up to 4 MB flash and up to 3 MB SRAM | No radio | PSA Certified Level 3 and SESIP3 (2021) | [S15], [S16] | Medium |

## Gaps and conflicts

- **Energy per inference:** no vendor product page states an energy-per-inference figure for its NPU or accelerator; the EFR32MG24's MLPerf Tiny anomaly-detection energy comes from an undated press article [S5] (see `benchmarks.md`).
- **NPU precision:** Nordic does not state the Axon NPU's precision or GOPS [S2][S3]; Silicon Labs' product page names the accelerator but no precision or throughput [S4]; Alif states 46 GOPS without the precision [S10], so INT8 is an assumption [A2].
- **Certification levels:** only the nRF54L15 (PSA Certified Level 1 [S8]) and the STM32U585 (PSA Certified Level 3, SESIP3 [S15]) have a confirmed certificate here; the STM32WBA55 page says "SESIP level 3 target" [S6] and the series page "based on SESIP3 and Arm PSA L3 device capability" [S7]; the levels for the nRF54LM20B, EFR32MG24, Balletto B1, ESP32-H2 and CC2340R5 were not found.
- **Process:** only Alif states its node (22 nm FD-SOI) [S10].
- **Prices:** only the nRF54L15 (distributor, from USD 2.96 [S9]) and the CC2340 family (USD 0.79 at 1,000 units, a 2022 press release [S14]) have a public price here; the EFR32MG24 device page lists no chip price [S17]. The Balletto B1 figure is a kit price, not a chip price [S11].
- **Conflict, CC2340R5 SRAM:** the 2022 press release lists 36 KB of RAM [S14]; the current product page says up to 64 KB SRAM [S13]. The current page is kept.
- **Conflict, Balletto memory:** the product page gives "up to 4 MB" of combined memory [S10]; the kit article gives 2 MB SRAM and 1.8 MB NVM [S11]. Both kept, labelled.
- **Supply voltage of the RX currents:** Nordic states 3 V [S1][S2]; the others give no voltage on the pages read, so 3.0 V is assumed for all [A1].
- **Products left out:** NXP and Infineon wireless MCUs, and Ambiq's Bluetooth parts, were not fetched in this round (research budget); they stay out of the scorecard until a refresh.

## Sources

- [S1] Nordic Semiconductor, "nRF54L15" product page, undated, https://www.nordicsemi.com/Products/nRF54L15 (accessed 2026-12-14; stored copy of 2026-12-13)
- [S2] Nordic Semiconductor, "nRF54LM20B" product page, undated, https://www.nordicsemi.com/Products/nRF54LM20B (accessed 2026-12-14)
- [S3] Nordic Semiconductor, "Nordic Semiconductor simplifies edge AI for billions of IoT devices", 2026-01-06, https://www.nordicsemi.com/Nordic-news/2026/01/nRF54L-Series-SoC-with-NPU-and-Nordic-Edge-AI-Lab-make-on-device-intelligence-easily-accessible (accessed 2026-12-14)
- [S4] Silicon Labs, "EFR32MG24 Series 2 SoCs" product page, undated, https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs (accessed 2026-12-14)
- [S5] eeNews Europe, "Silicon Labs details hardware ML on wireless chip", undated, https://www.eenewseurope.com/en/silicon-labs-details-hardware-ml-on-wireless-chip (accessed 2026-12-14)
- [S6] STMicroelectronics, "STM32WBA55CG" product page, undated, https://www.st.com/en/microcontrollers-microprocessors/stm32wba55cg.html (accessed 2026-12-14)
- [S7] STMicroelectronics, "STM32WBA series" page, undated, https://www.st.com/en/microcontrollers-microprocessors/stm32wba-series.html (accessed 2026-12-14; stored copy of 2026-12-11)
- [S8] PSA Certified, "nRF54L15, nRF54L10" certified product entry, certificate issued 2026-01-15, https://products.psacertified.org/products/nrf54l15-nrf54l10 (accessed 2026-12-14)
- [S9] LCSC, "NRF54L15-QFAA-R" product page, undated, https://www.lcsc.com/product-detail/C42458750.html (accessed 2026-12-14; stored copy of 2026-12-13)
- [S10] Alif Semiconductor, "Balletto" product page, undated, https://alifsemi.com/products/balletto (accessed 2026-12-14)
- [S11] CNX Software, "Alif Semi Balletto B1 and Ensemble E1C StartKits feature Cortex-M55, Ethos-U55 MCU for IoT and edge AI", 2026-09-15, https://www.cnx-software.com/2026/09/15/alif-semi-balletto-b1-and-ensemble-e1c-startkits-feature-cortex-m55-ethos-u55-mcu-for-iot-and-edge-ai/ (accessed 2026-12-14)
- [S12] Espressif, "ESP32-H2" product page, undated, https://www.espressif.com/en/products/socs/esp32-h2 (accessed 2026-12-14)
- [S13] Texas Instruments, "CC2340R5" product page, undated, https://www.ti.com/product/CC2340R5 (accessed 2026-12-14; stored copy of 2026-12-14)
- [S14] Texas Instruments, "New Bluetooth LE wireless MCUs make high-quality RF and power performance more affordable", 2022-06-21, https://ti.com/about-ti/newsroom/news-releases/2022/2022-06-21-new-bluetooth--le-wireless-mcus-make-high-quality-rf-and-power-performance-more-affordable.html (accessed 2026-12-14)
- [S15] EE Journal (ST press release), "STMicroelectronics STM32U5 general-purpose microcontrollers achieve PSA Certified Level 3 and SESIP3 security certifications", 2021-08-04, https://www.eejournal.com/industry_news/stmicroelectronics-stm32u5-general-purpose-microcontrollers-achieve-psa-certified-level-3-and-sesip3-security-certifications/ (accessed 2026-12-14)
- [S16] STMicroelectronics, "STM32U5 series" page, undated, https://www.st.com/en/microcontrollers-microprocessors/stm32u5-series.html (accessed 2026-12-14)
- [S17] Silicon Labs, "EFR32MG24B220F1536IM48" device page, undated, https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs/device.efr32mg24b220f1536im48 (accessed 2026-12-14)

## Assumptions

- [A1] Power (W) = vendor RX current at 1 Mbit/s Bluetooth LE × 3.0 V: nRF54L15 3.4 mA [S1], nRF54LM20B 3.3 mA [S2], EFR32MG24 4.4 mA [S4], STM32WBA55 4.4 mA [S6], Balletto B1 1.5 mA [S10], CC2340R5 5.3 mA [S13]. Nordic states 3 V; for the others the supply voltage of the figure is not stated on the page read, so 3.0 V is assumed and the cell is a comparison basis, not a measured chip power.
- [A2] Balletto B1 Peak TOPS: the vendor states 46 GOPS (0.046 TOPS) for its Ethos-U55 with 128 MACs per clock [S10] without naming the precision; INT8, the Ethos-U55's 8-bit mode, is assumed. TOPS/W is left `n/a` because no NPU power is stated.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: eight products (seven wireless MCUs and one security reference) mined from vendor pages, a PSA certificate, a distributor page and press releases |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
